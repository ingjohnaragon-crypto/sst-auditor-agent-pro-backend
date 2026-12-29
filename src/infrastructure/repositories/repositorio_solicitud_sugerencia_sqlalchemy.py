"""Implementación SQLAlchemy de solicitudes de sugerencia."""

from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.models.solicitud_sugerencia import SolicitudSugerencia, TipoSolicitudSugerencia
from src.domain.repositories.repositorio_solicitud_sugerencia import (
    RepositorioSolicitudSugerencia,
)
from src.infrastructure.database.modelos.solicitud_sugerencia_orm import SolicitudSugerenciaORM


class RepositorioSolicitudSugerenciaSQLAlchemy(RepositorioSolicitudSugerencia):
    def __init__(self, sesion: AsyncSession) -> None:
        self._sesion = sesion

    async def guardar(self, solicitud: SolicitudSugerencia) -> SolicitudSugerencia:
        fila = SolicitudSugerenciaORM(
            id=solicitud.id if solicitud.id is not None else uuid4(),
            usuario_id=solicitud.usuario_id,
            empresa_id=solicitud.empresa_id,
            peligro_id=solicitud.peligro_id,
            evaluacion_id=solicitud.evaluacion_id,
            tipo=solicitud.tipo.value,
            fecha_creacion=solicitud.fecha_creacion,
        )
        self._sesion.add(fila)
        await self._sesion.flush()
        await self._sesion.refresh(fila)
        return SolicitudSugerencia(
            id=fila.id,
            usuario_id=fila.usuario_id,
            empresa_id=fila.empresa_id,
            tipo=TipoSolicitudSugerencia(fila.tipo),
            peligro_id=fila.peligro_id,
            evaluacion_id=fila.evaluacion_id,
            fecha_creacion=fila.fecha_creacion,
        )
