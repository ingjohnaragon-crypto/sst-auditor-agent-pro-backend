"""Implementación SQLAlchemy del puerto `RepositorioPerfil`."""

from uuid import UUID, uuid4

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.models.perfil import Perfil
from src.domain.models.permiso import Permiso
from src.domain.repositories.repositorio_perfil import RepositorioPerfil
from src.infrastructure.database.modelos.accesos_orm import (
    FuncionalidadORM,
    PerfilORM,
    PerfilPermisoORM,
    PermisoORM,
    UsuarioPerfilORM,
)


class RepositorioPerfilSQLAlchemy(RepositorioPerfil):
    """Persistencia de perfiles y de sus permisos."""

    def __init__(self, sesion: AsyncSession) -> None:
        self._sesion = sesion

    async def guardar(self, perfil: Perfil) -> Perfil:
        fila = await self._sesion.get(PerfilORM, perfil.id) if perfil.id is not None else None
        if fila is None:
            fila = PerfilORM(
                id=perfil.id if perfil.id is not None else uuid4(),
                codigo=perfil.codigo,
                nombre=perfil.nombre,
                descripcion=perfil.descripcion,
                es_sistema=perfil.es_sistema,
            )
            self._sesion.add(fila)
        else:
            fila.nombre = perfil.nombre
            fila.descripcion = perfil.descripcion
        await self._sesion.flush()
        await self._reemplazar_permisos(fila.id, perfil.permisos)
        await self._sesion.refresh(fila)
        return await self._a_dominio(fila)

    async def buscar_por_id(self, id: UUID) -> Perfil | None:
        fila = await self._sesion.get(PerfilORM, id)
        return await self._a_dominio(fila) if fila is not None else None

    async def buscar_por_codigo(self, codigo: str) -> Perfil | None:
        consulta = select(PerfilORM).where(PerfilORM.codigo == codigo)
        fila = (await self._sesion.execute(consulta)).scalar_one_or_none()
        return await self._a_dominio(fila) if fila is not None else None

    async def buscar_por_nombre(self, nombre: str) -> Perfil | None:
        consulta = select(PerfilORM).where(func.lower(PerfilORM.nombre) == nombre.strip().lower())
        fila = (await self._sesion.execute(consulta)).scalar_one_or_none()
        return await self._a_dominio(fila) if fila is not None else None

    async def listar(self) -> list[Perfil]:
        consulta = select(PerfilORM).order_by(PerfilORM.nombre)
        filas = (await self._sesion.execute(consulta)).scalars().all()
        return [await self._a_dominio(fila) for fila in filas]

    async def borrar(self, id: UUID) -> None:
        fila = await self._sesion.get(PerfilORM, id)
        if fila is not None:
            await self._sesion.delete(fila)
            await self._sesion.flush()

    async def contar_usuarios(self, perfil_id: UUID) -> int:
        consulta = (
            select(func.count())
            .select_from(UsuarioPerfilORM)
            .where(UsuarioPerfilORM.perfil_id == perfil_id)
        )
        return int((await self._sesion.execute(consulta)).scalar_one())

    async def _reemplazar_permisos(self, perfil_id: UUID, permisos: list[Permiso]) -> None:
        await self._sesion.execute(
            delete(PerfilPermisoORM).where(PerfilPermisoORM.perfil_id == perfil_id)
        )
        for permiso in permisos:
            if permiso.id is None:
                continue
            self._sesion.add(PerfilPermisoORM(perfil_id=perfil_id, permiso_id=permiso.id))
        await self._sesion.flush()

    async def _a_dominio(self, fila: PerfilORM) -> Perfil:
        consulta = (
            select(PermisoORM, FuncionalidadORM)
            .join(PerfilPermisoORM, PerfilPermisoORM.permiso_id == PermisoORM.id)
            .join(FuncionalidadORM, FuncionalidadORM.id == PermisoORM.funcionalidad_id)
            .where(PerfilPermisoORM.perfil_id == fila.id)
        )
        filas = (await self._sesion.execute(consulta)).all()
        permisos = [
            Permiso(
                id=permiso.id,
                funcionalidad_id=permiso.funcionalidad_id,
                funcionalidad_codigo=funcionalidad.codigo,
                accion=permiso.accion,
                codigo=permiso.codigo,
                reservado=permiso.reservado,
                fecha_creacion=permiso.fecha_creacion,
                fecha_actualizacion=permiso.fecha_actualizacion,
            )
            for permiso, funcionalidad in filas
        ]
        return Perfil(
            id=fila.id,
            codigo=fila.codigo,
            nombre=fila.nombre,
            descripcion=fila.descripcion,
            es_sistema=fila.es_sistema,
            permisos=permisos,
            fecha_creacion=fila.fecha_creacion,
            fecha_actualizacion=fila.fecha_actualizacion,
        )
