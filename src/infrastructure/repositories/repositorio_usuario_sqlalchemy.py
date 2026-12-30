"""Implementación SQLAlchemy del puerto `RepositorioUsuario`."""

from uuid import UUID, uuid4

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.models.perfil import CODIGO_PERFIL_SUPERADMIN, PerfilAsignado
from src.domain.models.usuario import RolUsuario, Usuario
from src.domain.repositories.repositorio_usuario import RepositorioUsuario
from src.infrastructure.database.modelos.accesos_orm import (
    PerfilORM,
    PerfilPermisoORM,
    PermisoORM,
    UsuarioPerfilORM,
)
from src.infrastructure.database.modelos.usuario_orm import UsuarioORM


class RepositorioUsuarioSQLAlchemy(RepositorioUsuario):
    """Persistencia de `Usuario` sobre la tabla `usuarios` — devuelve dominio, nunca ORM."""

    def __init__(self, sesion: AsyncSession) -> None:
        self._sesion = sesion

    async def buscar_por_correo(self, correo: str) -> Usuario | None:
        consulta = select(UsuarioORM).where(UsuarioORM.correo == correo.lower())
        fila = (await self._sesion.execute(consulta)).scalar_one_or_none()
        return self._a_dominio(fila) if fila is not None else None

    async def buscar_por_id(self, id: UUID) -> Usuario | None:
        fila = await self._sesion.get(UsuarioORM, id)
        return self._a_dominio(fila) if fila is not None else None

    async def guardar(self, usuario: Usuario) -> Usuario:
        fila = self._a_orm(usuario)
        fila = await self._sesion.merge(fila)
        await self._sesion.flush()
        await self._sesion.refresh(fila)
        return self._a_dominio(fila)

    async def existe_por_correo(self, correo: str) -> bool:
        consulta = select(UsuarioORM.id).where(UsuarioORM.correo == correo.lower())
        return (await self._sesion.execute(consulta)).scalar_one_or_none() is not None

    async def listar(self) -> list[Usuario]:
        consulta = select(UsuarioORM).order_by(UsuarioORM.nombre_completo)
        filas = (await self._sesion.execute(consulta)).scalars().all()
        return [self._a_dominio(fila) for fila in filas]

    async def reemplazar_perfiles(self, usuario_id: UUID, perfil_ids: list[UUID]) -> None:
        await self._sesion.execute(
            delete(UsuarioPerfilORM).where(UsuarioPerfilORM.usuario_id == usuario_id)
        )
        vistos: set[UUID] = set()
        for perfil_id in perfil_ids:
            if perfil_id in vistos:
                continue
            self._sesion.add(UsuarioPerfilORM(usuario_id=usuario_id, perfil_id=perfil_id))
            vistos.add(perfil_id)
        await self._sesion.flush()

    async def obtener_perfiles(self, usuario_id: UUID) -> list[PerfilAsignado]:
        consulta = (
            select(PerfilORM)
            .join(UsuarioPerfilORM, UsuarioPerfilORM.perfil_id == PerfilORM.id)
            .where(UsuarioPerfilORM.usuario_id == usuario_id)
            .order_by(PerfilORM.nombre)
        )
        filas = (await self._sesion.execute(consulta)).scalars().all()
        return [
            PerfilAsignado(id=fila.id, codigo=fila.codigo, nombre=fila.nombre) for fila in filas
        ]

    async def obtener_permisos_efectivos(self, usuario_id: UUID) -> frozenset[str]:
        consulta = (
            select(PermisoORM.codigo)
            .join(PerfilPermisoORM, PerfilPermisoORM.permiso_id == PermisoORM.id)
            .join(UsuarioPerfilORM, UsuarioPerfilORM.perfil_id == PerfilPermisoORM.perfil_id)
            .where(UsuarioPerfilORM.usuario_id == usuario_id)
            .distinct()
        )
        filas = (await self._sesion.execute(consulta)).scalars().all()
        return frozenset(filas)

    async def obtener_acceso_sesion(
        self, usuario_id: UUID
    ) -> tuple[tuple[PerfilAsignado, ...], frozenset[str]]:
        consulta = (
            select(PerfilORM, PermisoORM.codigo)
            .join(UsuarioPerfilORM, UsuarioPerfilORM.perfil_id == PerfilORM.id)
            .outerjoin(PerfilPermisoORM, PerfilPermisoORM.perfil_id == PerfilORM.id)
            .outerjoin(PermisoORM, PermisoORM.id == PerfilPermisoORM.permiso_id)
            .where(UsuarioPerfilORM.usuario_id == usuario_id)
            .order_by(PerfilORM.nombre)
        )
        filas = (await self._sesion.execute(consulta)).all()
        perfiles: dict[UUID, PerfilAsignado] = {}
        permisos: set[str] = set()
        for perfil, codigo in filas:
            perfiles[perfil.id] = PerfilAsignado(
                id=perfil.id, codigo=perfil.codigo, nombre=perfil.nombre
            )
            if codigo:
                permisos.add(codigo)
        return tuple(perfiles.values()), frozenset(permisos)

    async def contar_superadmins_activos(self) -> int:
        consulta = (
            select(func.count())
            .select_from(UsuarioORM)
            .join(UsuarioPerfilORM, UsuarioPerfilORM.usuario_id == UsuarioORM.id)
            .join(PerfilORM, PerfilORM.id == UsuarioPerfilORM.perfil_id)
            .where(
                UsuarioORM.activo.is_(True),
                PerfilORM.codigo == CODIGO_PERFIL_SUPERADMIN,
            )
        )
        return int((await self._sesion.execute(consulta)).scalar_one())

    async def bloquear_superadmins_activos(self) -> list[UUID]:
        consulta = (
            select(UsuarioORM.id)
            .join(UsuarioPerfilORM, UsuarioPerfilORM.usuario_id == UsuarioORM.id)
            .join(PerfilORM, PerfilORM.id == UsuarioPerfilORM.perfil_id)
            .where(
                UsuarioORM.activo.is_(True),
                PerfilORM.codigo == CODIGO_PERFIL_SUPERADMIN,
            )
            .with_for_update()
        )
        filas = (await self._sesion.execute(consulta)).scalars().all()
        return list(filas)

    @staticmethod
    def _a_dominio(fila: UsuarioORM) -> Usuario:
        return Usuario(
            id=fila.id,
            nombre_completo=fila.nombre_completo,
            correo=fila.correo,
            hash_contrasena=fila.hash_contrasena,
            rol=RolUsuario(fila.rol) if fila.rol is not None else None,
            activo=fila.activo,
            fecha_creacion=fila.fecha_creacion,
            fecha_actualizacion=fila.fecha_actualizacion,
        )

    @staticmethod
    def _a_orm(usuario: Usuario) -> UsuarioORM:
        return UsuarioORM(
            id=usuario.id if usuario.id is not None else uuid4(),
            nombre_completo=usuario.nombre_completo,
            correo=usuario.correo,
            hash_contrasena=usuario.hash_contrasena,
            rol=usuario.rol.value if usuario.rol is not None else None,
            activo=usuario.activo,
        )
