"""Servicio de indicadores: factor vigente, sentidos y congelado del período."""

from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from src.application.dto.solicitud_indicadores import (
    SolicitudCalcularIndicadores,
    SolicitudGuardarPeriodoIndicador,
)
from src.application.services.servicio_indicadores_sst import ServicioIndicadoresSst
from src.domain.exceptions.estadisticas_sst import ValorEstadisticoInvalidoError
from src.domain.models.empresa import Empresa
from src.domain.models.parametricas_indicadores import (
    CODIGO_INDICADORES_FACTOR,
    CODIGO_INDICADORES_SENTIDOS,
)
from src.domain.models.parametro_normativo import ParametroNormativo
from src.domain.models.periodo_indicador import PeriodoIndicador
from src.domain.models.vigencia_parametro import VigenciaParametro
from src.domain.services.calculos_estadisticos_sst import (
    SentidoMeta,
    calcular_tasa_frecuencia,
    comparar_meta_anual,
)


def _empresa() -> Empresa:
    empresa = Empresa.crear(
        razon_social="Acme SST SAS",
        nit="900123456-1",
        actividad_economica="Consultoría",
        nivel_riesgo_arl="II",
        numero_trabajadores=10,
    )
    empresa.id = uuid4()
    return empresa


def _solicitud_calculo() -> SolicitudCalcularIndicadores:
    return SolicitudCalcularIndicadores(
        numero_accidentes=2,
        dias_incapacidad=1,
        dias_cargados=1,
        horas_trabajadas=Decimal("240000"),
        periodos_transcurridos=6,
        periodos_totales=12,
        meta_frecuencia=Decimal("5"),
        sentido_frecuencia=SentidoMeta.MINIMIZAR,
        meta_severidad=Decimal("0"),
        sentido_severidad=SentidoMeta.MINIMIZAR,
    )


def _repo_indicadores(factor: int, sentidos: list[str]) -> AsyncMock:
    repo = AsyncMock()
    parametros: dict[str, ParametroNormativo] = {}
    vigencias: dict[object, VigenciaParametro] = {}
    valores = {
        CODIGO_INDICADORES_FACTOR: factor,
        CODIGO_INDICADORES_SENTIDOS: sentidos,
    }
    for codigo, valor in valores.items():
        parametro = ParametroNormativo.crear(codigo, "INDICADORES", codigo)
        parametro.id = uuid4()
        parametros[codigo] = parametro
        vigencia = VigenciaParametro.crear(parametro.id, date_seed(), valor)
        vigencia.id = uuid4()
        vigencias[parametro.id] = vigencia
        vigencias[vigencia.id] = vigencia
    repo.buscar_por_codigo.side_effect = lambda codigo: parametros.get(codigo)
    repo.obtener_vigencia_activa.side_effect = lambda parametro_id, _fecha: vigencias.get(
        parametro_id
    )
    repo.buscar_vigencia_por_id.side_effect = lambda vigencia_id: vigencias.get(vigencia_id)
    return repo


def date_seed():
    from datetime import date

    return date(2015, 5, 26)


@pytest.fixture
def repos() -> dict[str, AsyncMock]:
    return {"empresa": AsyncMock(), "periodos": AsyncMock()}


async def test_should_usar_240000_when_sin_fila_parametrica(
    repos: dict[str, AsyncMock],
) -> None:
    empresa = _empresa()
    repos["empresa"].buscar_por_id.return_value = empresa
    servicio = ServicioIndicadoresSst(repos["empresa"], repos["periodos"])
    respuesta = await servicio.calcular(empresa.id, _solicitud_calculo())  # type: ignore[arg-type]
    esperado = calcular_tasa_frecuencia(2, Decimal("240000"))
    assert respuesta.tasa_frecuencia == esperado


async def test_should_usar_factor_vigente_when_parametrica_distinta(
    repos: dict[str, AsyncMock],
) -> None:
    empresa = _empresa()
    repos["empresa"].buscar_por_id.return_value = empresa
    servicio = ServicioIndicadoresSst(
        repos["empresa"],
        repos["periodos"],
        repositorio_parametro=_repo_indicadores(200000, ["MINIMIZAR", "MAXIMIZAR"]),
    )
    respuesta = await servicio.calcular(empresa.id, _solicitud_calculo())  # type: ignore[arg-type]
    esperado = calcular_tasa_frecuencia(2, Decimal("240000"), factor=Decimal("200000"))
    assert respuesta.tasa_frecuencia == esperado
    assert respuesta.tasa_frecuencia != calcular_tasa_frecuencia(2, Decimal("240000"))


async def test_should_rechazar_sentido_when_fuera_de_vigencia(
    repos: dict[str, AsyncMock],
) -> None:
    empresa = _empresa()
    repos["empresa"].buscar_por_id.return_value = empresa
    servicio = ServicioIndicadoresSst(
        repos["empresa"],
        repos["periodos"],
        repositorio_parametro=_repo_indicadores(240000, ["MINIMIZAR"]),
    )
    solicitud = _solicitud_calculo()
    solicitud.sentido_frecuencia = SentidoMeta.MAXIMIZAR
    with pytest.raises(ValorEstadisticoInvalidoError):
        await servicio.calcular(empresa.id, solicitud)  # type: ignore[arg-type]


async def test_should_congelar_mapa_when_guardar_periodo(
    repos: dict[str, AsyncMock],
) -> None:
    empresa = _empresa()
    repos["empresa"].buscar_por_id.return_value = empresa
    repos["periodos"].existe.return_value = False
    repo_parametro = _repo_indicadores(240000, ["MINIMIZAR", "MAXIMIZAR"])

    async def _guardar(periodo: PeriodoIndicador) -> PeriodoIndicador:
        periodo.id = uuid4()
        periodo.fecha_creacion = datetime.now(UTC)
        periodo.fecha_actualizacion = datetime.now(UTC)
        return periodo

    repos["periodos"].guardar.side_effect = _guardar
    servicio = ServicioIndicadoresSst(
        repos["empresa"],
        repos["periodos"],
        repositorio_parametro=repo_parametro,
    )
    solicitud = SolicitudGuardarPeriodoIndicador(
        **_solicitud_calculo().model_dump(),
        anio=2026,
        mes=3,
    )
    respuesta = await servicio.guardar(empresa.id, solicitud)  # type: ignore[arg-type]
    assert respuesta.vigencias_indicadores is not None
    assert set(respuesta.vigencias_indicadores) == {
        CODIGO_INDICADORES_FACTOR,
        CODIGO_INDICADORES_SENTIDOS,
    }
    assert repo_parametro.marcar_uso.await_count == 2


async def test_should_devolver_tasas_persistidas_when_listar(
    repos: dict[str, AsyncMock],
) -> None:
    empresa = _empresa()
    repos["empresa"].buscar_por_id.return_value = empresa
    meta = comparar_meta_anual(Decimal("4.00"), Decimal("5"), SentidoMeta.MINIMIZAR)
    periodo = PeriodoIndicador.crear(
        empresa_id=empresa.id,  # type: ignore[arg-type]
        anio=2026,
        mes=1,
        numero_accidentes=2,
        dias_incapacidad=1,
        dias_cargados=1,
        horas_trabajadas=Decimal("240000"),
        periodos_transcurridos=6,
        periodos_totales=12,
        tasa_frecuencia=Decimal("1.11"),
        tasa_severidad=Decimal("2.22"),
        frecuencia_proyectada=Decimal("4.00"),
        severidad_proyectada=Decimal("4.00"),
        meta_frecuencia=meta,
        meta_severidad=meta,
    )
    periodo.id = uuid4()
    repos["periodos"].listar_por_empresa.return_value = [periodo]
    servicio = ServicioIndicadoresSst(
        repos["empresa"],
        repos["periodos"],
        repositorio_parametro=_repo_indicadores(200000, ["MINIMIZAR", "MAXIMIZAR"]),
    )
    listado = await servicio.listar(empresa.id)  # type: ignore[arg-type]
    assert listado[0].tasa_frecuencia == Decimal("1.11")
