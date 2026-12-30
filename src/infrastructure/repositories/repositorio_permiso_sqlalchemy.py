"""Implementación SQLAlchemy del catálogo de funcionalidades y permisos."""

from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.models.funcionalidad import Funcionalidad
from src.domain.models.permiso import Permiso
from src.domain.repositories.repositorio_permiso import RepositorioPermiso
from src.infrastructure.database.modelos.accesos_orm import FuncionalidadORM, PermisoORM


class RepositorioPermisoSQLAlchemy(RepositorioPermiso):
    """Persistencia del catálogo de accesos."""

    def __init__(self, sesion: AsyncSession) -> None:
        self._sesion = sesion

    async def guardar_funcionalidad(self, funcionalidad: Funcionalidad) -> Funcionalidad:
        existente = await self.buscar_funcionalidad_por_codigo(funcionalidad.codigo)
        if existente is not None and existente.id is not None:
            fila = await self._sesion.get(FuncionalidadORM, existente.id)
            if fila is None:
                raise RuntimeError("La funcionalidad existía y desapareció")
            fila.nombre = funcionalidad.nombre
            fila.orden = funcionalidad.orden
            await self._sesion.flush()
            await self._sesion.refresh(fila)
            return self._funcionalidad_a_dominio(fila)
        fila = FuncionalidadORM(
            id=funcionalidad.id if funcionalidad.id is not None else uuid4(),
            codigo=funcionalidad.codigo,
            nombre=funcionalidad.nombre,
            orden=funcionalidad.orden,
        )
        self._sesion.add(fila)
        await self._sesion.flush()
        await self._sesion.refresh(fila)
        return self._funcionalidad_a_dominio(fila)

    async def listar_funcionalidades(self) -> list[Funcionalidad]:
        consulta = select(FuncionalidadORM).order_by(
            FuncionalidadORM.orden, FuncionalidadORM.codigo
        )
        filas = (await self._sesion.execute(consulta)).scalars().all()
        return [self._funcionalidad_a_dominio(fila) for fila in filas]

    async def buscar_funcionalidad_por_codigo(self, codigo: str) -> Funcionalidad | None:
        consulta = select(FuncionalidadORM).where(FuncionalidadORM.codigo == codigo.lower())
        fila = (await self._sesion.execute(consulta)).scalar_one_or_none()
        return self._funcionalidad_a_dominio(fila) if fila is not None else None

    async def guardar(self, permiso: Permiso) -> Permiso:
        existente = await self.buscar_por_codigo(permiso.codigo)
        if existente is not None and existente.id is not None:
            fila = await self._sesion.get(PermisoORM, existente.id)
            if fila is None:
                raise RuntimeError("El permiso existía y desapareció")
            fila.reservado = permiso.reservado
            await self._sesion.flush()
            await self._sesion.refresh(fila)
            return await self._permiso_a_dominio(fila)
        fila = PermisoORM(
            id=permiso.id if permiso.id is not None else uuid4(),
            funcionalidad_id=permiso.funcionalidad_id,
            accion=permiso.accion,
            codigo=permiso.codigo,
            reservado=permiso.reservado,
        )
        self._sesion.add(fila)
        await self._sesion.flush()
        await self._sesion.refresh(fila)
        return await self._permiso_a_dominio(fila)

    async def listar(self) -> list[Permiso]:
        consulta = select(PermisoORM).order_by(PermisoORM.codigo)
        filas = (await self._sesion.execute(consulta)).scalars().all()
        return [await self._permiso_a_dominio(fila) for fila in filas]

    async def buscar_por_codigo(self, codigo: str) -> Permiso | None:
        consulta = select(PermisoORM).where(PermisoORM.codigo == codigo)
        fila = (await self._sesion.execute(consulta)).scalar_one_or_none()
        return await self._permiso_a_dominio(fila) if fila is not None else None

    async def buscar_por_id(self, id: UUID) -> Permiso | None:
        fila = await self._sesion.get(PermisoORM, id)
        return await self._permiso_a_dominio(fila) if fila is not None else None

    @staticmethod
    def _funcionalidad_a_dominio(fila: FuncionalidadORM) -> Funcionalidad:
        return Funcionalidad(
            id=fila.id,
            codigo=fila.codigo,
            nombre=fila.nombre,
            orden=fila.orden,
            fecha_creacion=fila.fecha_creacion,
            fecha_actualizacion=fila.fecha_actualizacion,
        )

    async def _permiso_a_dominio(self, fila: PermisoORM) -> Permiso:
        funcionalidad = await self._sesion.get(FuncionalidadORM, fila.funcionalidad_id)
        codigo_funcionalidad = funcionalidad.codigo if funcionalidad is not None else ""
        return Permiso(
            id=fila.id,
            funcionalidad_id=fila.funcionalidad_id,
            funcionalidad_codigo=codigo_funcionalidad,
            accion=fila.accion,
            codigo=fila.codigo,
            reservado=fila.reservado,
            fecha_creacion=fila.fecha_creacion,
            fecha_actualizacion=fila.fecha_actualizacion,
        )
