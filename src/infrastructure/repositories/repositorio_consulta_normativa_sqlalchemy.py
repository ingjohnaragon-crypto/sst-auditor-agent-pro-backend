"""Implementación SQLAlchemy de consultas normativas."""

from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.models.consulta_normativa import ConsultaNormativa
from src.domain.repositories.repositorio_consulta_normativa import RepositorioConsultaNormativa
from src.infrastructure.database.modelos.consulta_normativa_orm import ConsultaNormativaORM


class RepositorioConsultaNormativaSQLAlchemy(RepositorioConsultaNormativa):
    def __init__(self, sesion: AsyncSession) -> None:
        self._sesion = sesion

    async def guardar(self, consulta: ConsultaNormativa) -> ConsultaNormativa:
        fila = ConsultaNormativaORM(
            id=consulta.id if consulta.id is not None else uuid4(),
            usuario_id=consulta.usuario_id,
            empresa_id=consulta.empresa_id,
            pregunta=consulta.pregunta,
            respuesta=consulta.respuesta,
            fecha_creacion=consulta.fecha_creacion,
        )
        self._sesion.add(fila)
        await self._sesion.flush()
        await self._sesion.refresh(fila)
        return self._a_dominio(fila)

    async def listar_por_empresa(self, empresa_id: UUID) -> list[ConsultaNormativa]:
        consulta = (
            select(ConsultaNormativaORM)
            .where(ConsultaNormativaORM.empresa_id == empresa_id)
            .order_by(ConsultaNormativaORM.fecha_creacion)
        )
        filas = (await self._sesion.execute(consulta)).scalars().all()
        return [self._a_dominio(fila) for fila in filas]

    @staticmethod
    def _a_dominio(fila: ConsultaNormativaORM) -> ConsultaNormativa:
        return ConsultaNormativa(
            id=fila.id,
            usuario_id=fila.usuario_id,
            empresa_id=fila.empresa_id,
            pregunta=fila.pregunta,
            respuesta=fila.respuesta,
            fecha_creacion=fila.fecha_creacion,
        )
