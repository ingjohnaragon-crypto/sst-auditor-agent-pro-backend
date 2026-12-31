"""Implementación SQLAlchemy del puerto `RepositorioParametroNormativo`."""

from datetime import date
from uuid import UUID, uuid4

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.exceptions.parametricas import (
    ParametroNoEncontradoError,
    VigenciaNoEncontradaError,
)
from src.domain.models.parametro_normativo import ParametroNormativo
from src.domain.models.vigencia_parametro import VigenciaParametro, validar_conjunto_vigencias
from src.domain.repositories.repositorio_parametro_normativo import RepositorioParametroNormativo
from src.infrastructure.database.modelos.autoevaluacion_orm import AutoevaluacionORM
from src.infrastructure.database.modelos.evaluacion_riesgo_orm import EvaluacionRiesgoORM
from src.infrastructure.database.modelos.parametricas_orm import (
    ParametroNormativoORM,
    VigenciaParametroORM,
)
from src.infrastructure.database.modelos.periodo_indicador_orm import PeriodoIndicadorORM


class RepositorioParametroNormativoSQLAlchemy(RepositorioParametroNormativo):
    """Persistencia de parámetros normativos y vigencias."""

    def __init__(self, sesion: AsyncSession) -> None:
        self._sesion = sesion

    async def guardar_parametro(self, parametro: ParametroNormativo) -> ParametroNormativo:
        fila = (
            await self._sesion.get(ParametroNormativoORM, parametro.id)
            if parametro.id is not None
            else None
        )
        if fila is None:
            fila = ParametroNormativoORM(
                id=parametro.id if parametro.id is not None else uuid4(),
                codigo=parametro.codigo,
                norma_origen=parametro.norma_origen,
                nombre=parametro.nombre,
            )
            self._sesion.add(fila)
        else:
            fila.nombre = parametro.nombre
            fila.norma_origen = parametro.norma_origen
        await self._sesion.flush()
        await self._sesion.refresh(fila)
        return self._parametro_a_dominio(fila)

    async def buscar_por_id(self, id: UUID) -> ParametroNormativo | None:
        fila = await self._sesion.get(ParametroNormativoORM, id)
        return self._parametro_a_dominio(fila) if fila is not None else None

    async def buscar_por_codigo(self, codigo: str) -> ParametroNormativo | None:
        consulta = select(ParametroNormativoORM).where(
            ParametroNormativoORM.codigo == codigo.strip().lower()
        )
        fila = (await self._sesion.execute(consulta)).scalar_one_or_none()
        return self._parametro_a_dominio(fila) if fila is not None else None

    async def listar(self) -> list[ParametroNormativo]:
        consulta = select(ParametroNormativoORM).order_by(
            ParametroNormativoORM.norma_origen,
            ParametroNormativoORM.codigo,
        )
        filas = (await self._sesion.execute(consulta)).scalars().all()
        return [self._parametro_a_dominio(fila) for fila in filas]

    async def listar_por_norma(self, norma_origen: str) -> list[ParametroNormativo]:
        consulta = (
            select(ParametroNormativoORM)
            .where(ParametroNormativoORM.norma_origen == norma_origen.strip().upper())
            .order_by(ParametroNormativoORM.codigo)
        )
        filas = (await self._sesion.execute(consulta)).scalars().all()
        return [self._parametro_a_dominio(fila) for fila in filas]

    async def obtener_vigencia_activa(
        self, parametro_id: UUID, fecha: date
    ) -> VigenciaParametro | None:
        consulta = select(VigenciaParametroORM).where(
            VigenciaParametroORM.parametro_id == parametro_id,
            VigenciaParametroORM.vigencia_desde <= fecha,
        )
        filas = (await self._sesion.execute(consulta)).scalars().all()
        for fila in filas:
            vigencia = self._vigencia_a_dominio(fila)
            if vigencia.cubre(fecha):
                return vigencia
        return None

    async def listar_historial(self, parametro_id: UUID) -> list[VigenciaParametro]:
        consulta = (
            select(VigenciaParametroORM)
            .where(VigenciaParametroORM.parametro_id == parametro_id)
            .order_by(VigenciaParametroORM.vigencia_desde)
        )
        filas = (await self._sesion.execute(consulta)).scalars().all()
        return [self._vigencia_a_dominio(fila) for fila in filas]

    async def buscar_vigencia_por_id(self, vigencia_id: UUID) -> VigenciaParametro | None:
        fila = await self._sesion.get(VigenciaParametroORM, vigencia_id)
        return self._vigencia_a_dominio(fila) if fila is not None else None

    async def publicar(self, parametro_id: UUID, vigencia: VigenciaParametro) -> VigenciaParametro:
        parametro = await self._bloquear_parametro(parametro_id)
        if parametro is None:
            raise ParametroNoEncontradoError()

        historial = await self.listar_historial(parametro_id)
        abierta = next((item for item in historial if item.esta_abierta), None)
        if abierta is not None:
            abierta.cerrar_para_publicar(vigencia.vigencia_desde)
            await self._persistir_cierre(abierta)
            historial = [abierta if item.id == abierta.id else item for item in historial]

        nueva = VigenciaParametro.crear(
            parametro_id=parametro_id,
            vigencia_desde=vigencia.vigencia_desde,
            valor=vigencia.valor,
            publicada_por=vigencia.publicada_por,
        )
        validar_conjunto_vigencias(historial, nueva)
        fila = VigenciaParametroORM(
            id=uuid4(),
            parametro_id=parametro_id,
            vigencia_desde=nueva.vigencia_desde,
            vigencia_hasta=None,
            valor=nueva.valor,
            publicada_por=nueva.publicada_por,
            usada=False,
        )
        self._sesion.add(fila)
        await self._sesion.flush()
        await self._sesion.refresh(fila)
        return self._vigencia_a_dominio(fila)

    async def actualizar_valor(self, vigencia_id: UUID, valor: object) -> VigenciaParametro:
        fila = await self._sesion.get(VigenciaParametroORM, vigencia_id)
        if fila is None:
            raise VigenciaNoEncontradaError()
        vigencia = self._vigencia_a_dominio(fila)
        vigencia.actualizar_valor(valor)
        fila.valor = vigencia.valor
        await self._sesion.flush()
        await self._sesion.refresh(fila)
        return self._vigencia_a_dominio(fila)

    async def marcar_uso(self, vigencia_id: UUID) -> None:
        fila = await self._sesion.get(VigenciaParametroORM, vigencia_id)
        if fila is None:
            raise VigenciaNoEncontradaError()
        fila.usada = True
        await self._sesion.flush()

    async def esta_usada(self, vigencia_id: UUID) -> bool:
        fila = await self._sesion.get(VigenciaParametroORM, vigencia_id)
        if fila is None:
            raise VigenciaNoEncontradaError()
        return bool(fila.usada)

    async def contar_impacto(self, codigo: str, vigencia_id: UUID) -> tuple[int, int, int]:
        id_texto = str(vigencia_id)
        autoevaluaciones = await self._contar_mapa(
            select(AutoevaluacionORM.vigencias_res312), codigo, id_texto
        )
        evaluaciones = await self._contar_mapa(
            select(EvaluacionRiesgoORM.vigencias_gtc45), codigo, id_texto
        )
        periodos = await self._contar_mapa(
            select(PeriodoIndicadorORM.vigencias_indicadores), codigo, id_texto
        )
        return autoevaluaciones, evaluaciones, periodos

    async def _contar_mapa(
        self, consulta: Select[tuple[dict[str, str] | None]], codigo: str, vigencia_id: str
    ) -> int:
        filas = (await self._sesion.execute(consulta)).scalars().all()
        total = 0
        for mapa in filas:
            if isinstance(mapa, dict) and str(mapa.get(codigo, "")) == vigencia_id:
                total += 1
        return total

    async def _bloquear_parametro(self, parametro_id: UUID) -> ParametroNormativoORM | None:
        consulta = (
            select(ParametroNormativoORM)
            .where(ParametroNormativoORM.id == parametro_id)
            .with_for_update()
        )
        return (await self._sesion.execute(consulta)).scalar_one_or_none()

    async def _persistir_cierre(self, vigencia: VigenciaParametro) -> None:
        if vigencia.id is None:
            raise VigenciaNoEncontradaError()
        fila = await self._sesion.get(VigenciaParametroORM, vigencia.id)
        if fila is None:
            raise VigenciaNoEncontradaError()
        fila.vigencia_hasta = vigencia.vigencia_hasta
        await self._sesion.flush()

    @staticmethod
    def _parametro_a_dominio(fila: ParametroNormativoORM) -> ParametroNormativo:
        return ParametroNormativo(
            id=fila.id,
            codigo=fila.codigo,
            norma_origen=fila.norma_origen,
            nombre=fila.nombre,
            fecha_creacion=fila.fecha_creacion,
            fecha_actualizacion=fila.fecha_actualizacion,
        )

    @staticmethod
    def _vigencia_a_dominio(fila: VigenciaParametroORM) -> VigenciaParametro:
        return VigenciaParametro(
            id=fila.id,
            parametro_id=fila.parametro_id,
            vigencia_desde=fila.vigencia_desde,
            vigencia_hasta=fila.vigencia_hasta,
            valor=fila.valor,
            publicada_por=fila.publicada_por,
            publicada_en=fila.publicada_en,
            usada=bool(fila.usada),
            fecha_creacion=fila.fecha_creacion,
            fecha_actualizacion=fila.fecha_actualizacion,
        )
