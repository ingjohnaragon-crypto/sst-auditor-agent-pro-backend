"""Implementación SQLAlchemy de períodos de indicadores."""

from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.exceptions.indicadores_sst import PeriodoIndicadorDuplicadoError
from src.domain.models.periodo_indicador import PeriodoIndicador
from src.domain.repositories.repositorio_periodos_indicador import RepositorioPeriodosIndicador
from src.domain.services.calculos_estadisticos_sst import ResultadoMetaAnual, SentidoMeta
from src.infrastructure.database.mapa_vigencias import mapa_a_json, mapa_desde_json
from src.infrastructure.database.modelos.periodo_indicador_orm import PeriodoIndicadorORM


class RepositorioPeriodosIndicadorSQLAlchemy(RepositorioPeriodosIndicador):
    def __init__(self, sesion: AsyncSession) -> None:
        self._sesion = sesion

    async def guardar(self, periodo: PeriodoIndicador) -> PeriodoIndicador:
        fila = self._a_orm(periodo)
        try:
            self._sesion.add(fila)
            await self._sesion.flush()
            await self._sesion.refresh(fila)
        except IntegrityError as exc:
            raise PeriodoIndicadorDuplicadoError() from exc
        return self._a_dominio(fila)

    async def existe(self, empresa_id: UUID, anio: int, mes: int) -> bool:
        consulta = select(PeriodoIndicadorORM.id).where(
            PeriodoIndicadorORM.empresa_id == empresa_id,
            PeriodoIndicadorORM.anio == anio,
            PeriodoIndicadorORM.mes == mes,
        )
        return (await self._sesion.execute(consulta)).scalar_one_or_none() is not None

    async def listar_por_empresa(self, empresa_id: UUID) -> list[PeriodoIndicador]:
        consulta = (
            select(PeriodoIndicadorORM)
            .where(PeriodoIndicadorORM.empresa_id == empresa_id)
            .order_by(PeriodoIndicadorORM.anio, PeriodoIndicadorORM.mes)
        )
        filas = (await self._sesion.execute(consulta)).scalars().all()
        return [self._a_dominio(fila) for fila in filas]

    @staticmethod
    def _a_dominio(fila: PeriodoIndicadorORM) -> PeriodoIndicador:
        return PeriodoIndicador(
            id=fila.id,
            empresa_id=fila.empresa_id,
            anio=fila.anio,
            mes=fila.mes,
            numero_accidentes=fila.numero_accidentes,
            dias_incapacidad=fila.dias_incapacidad,
            dias_cargados=fila.dias_cargados,
            horas_trabajadas=fila.horas_trabajadas,
            periodos_transcurridos=fila.periodos_transcurridos,
            periodos_totales=fila.periodos_totales,
            tasa_frecuencia=fila.tasa_frecuencia,
            tasa_severidad=fila.tasa_severidad,
            frecuencia_proyectada=fila.frecuencia_proyectada,
            severidad_proyectada=fila.severidad_proyectada,
            meta_frecuencia=ResultadoMetaAnual(
                valor_proyectado=fila.frecuencia_proyectada,
                meta=fila.meta_frecuencia,
                sentido=SentidoMeta(fila.sentido_frecuencia),
                cumplida=fila.frecuencia_cumplida,
                desviacion_absoluta=fila.desviacion_absoluta_frecuencia,
                desviacion_porcentual=fila.desviacion_porcentual_frecuencia,
            ),
            meta_severidad=ResultadoMetaAnual(
                valor_proyectado=fila.severidad_proyectada,
                meta=fila.meta_severidad,
                sentido=SentidoMeta(fila.sentido_severidad),
                cumplida=fila.severidad_cumplida,
                desviacion_absoluta=fila.desviacion_absoluta_severidad,
                desviacion_porcentual=fila.desviacion_porcentual_severidad,
            ),
            vigencias_indicadores=(
                mapa_desde_json(fila.vigencias_indicadores) if fila.vigencias_indicadores else None
            ),
            fecha_creacion=fila.fecha_creacion,
            fecha_actualizacion=fila.fecha_actualizacion,
        )

    @staticmethod
    def _a_orm(periodo: PeriodoIndicador) -> PeriodoIndicadorORM:
        return PeriodoIndicadorORM(
            id=periodo.id if periodo.id is not None else uuid4(),
            empresa_id=periodo.empresa_id,
            anio=periodo.anio,
            mes=periodo.mes,
            numero_accidentes=periodo.numero_accidentes,
            dias_incapacidad=periodo.dias_incapacidad,
            dias_cargados=periodo.dias_cargados,
            horas_trabajadas=periodo.horas_trabajadas,
            periodos_transcurridos=periodo.periodos_transcurridos,
            periodos_totales=periodo.periodos_totales,
            tasa_frecuencia=periodo.tasa_frecuencia,
            tasa_severidad=periodo.tasa_severidad,
            frecuencia_proyectada=periodo.frecuencia_proyectada,
            severidad_proyectada=periodo.severidad_proyectada,
            meta_frecuencia=periodo.meta_frecuencia.meta,
            sentido_frecuencia=periodo.meta_frecuencia.sentido.value,
            frecuencia_cumplida=periodo.meta_frecuencia.cumplida,
            desviacion_absoluta_frecuencia=periodo.meta_frecuencia.desviacion_absoluta,
            desviacion_porcentual_frecuencia=periodo.meta_frecuencia.desviacion_porcentual,
            meta_severidad=periodo.meta_severidad.meta,
            sentido_severidad=periodo.meta_severidad.sentido.value,
            severidad_cumplida=periodo.meta_severidad.cumplida,
            desviacion_absoluta_severidad=periodo.meta_severidad.desviacion_absoluta,
            desviacion_porcentual_severidad=periodo.meta_severidad.desviacion_porcentual,
            vigencias_indicadores=(
                mapa_a_json(periodo.vigencias_indicadores)
                if periodo.vigencias_indicadores
                else None
            ),
            fecha_creacion=periodo.fecha_creacion,
            fecha_actualizacion=periodo.fecha_actualizacion,
        )
