"""Carga de paramétrica de indicadores desde el repositorio o el respaldo."""

from datetime import date
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

from src.application.services.cargar_parametrica_indicadores import (
    cargar_parametrica_indicadores,
)
from src.domain.models.parametricas_indicadores import (
    CODIGO_INDICADORES_FACTOR,
    CODIGO_INDICADORES_SENTIDOS,
    SENTIDOS_META_SEMILLA,
)
from src.domain.models.parametro_normativo import ParametroNormativo
from src.domain.models.vigencia_parametro import VigenciaParametro

VALORES = {
    CODIGO_INDICADORES_FACTOR: 240000,
    CODIGO_INDICADORES_SENTIDOS: list(SENTIDOS_META_SEMILLA),
}


async def test_should_usar_240000_when_repositorio_ausente() -> None:
    parametrica = await cargar_parametrica_indicadores(None)
    assert parametrica.factor == Decimal("240000")


async def test_should_usar_respaldo_when_falta_parametro() -> None:
    repo = AsyncMock()
    repo.buscar_por_codigo.return_value = None
    parametrica = await cargar_parametrica_indicadores(repo, date(2026, 1, 1))
    assert parametrica.factor == Decimal("240000")


async def test_should_leer_vigencia_when_dos_codigos_activos() -> None:
    repo = AsyncMock()
    parametros: dict[str, ParametroNormativo] = {}
    vigencias: dict[object, VigenciaParametro] = {}
    for codigo, valor in VALORES.items():
        parametro = ParametroNormativo.crear(codigo, "INDICADORES", codigo)
        parametro.id = uuid4()
        parametros[codigo] = parametro
        vigencias[parametro.id] = VigenciaParametro.crear(parametro.id, date(2015, 5, 26), valor)
    repo.buscar_por_codigo.side_effect = lambda codigo: parametros.get(codigo)
    repo.obtener_vigencia_activa.side_effect = lambda parametro_id, fecha: vigencias.get(
        parametro_id
    )
    parametrica = await cargar_parametrica_indicadores(repo, date(2026, 6, 1))
    assert parametrica.factor == Decimal("240000")


async def test_should_usar_respaldo_when_no_hay_vigencia() -> None:
    repo = AsyncMock()
    parametro = ParametroNormativo.crear(CODIGO_INDICADORES_FACTOR, "INDICADORES", "Factor")
    parametro.id = uuid4()
    repo.buscar_por_codigo.return_value = parametro
    repo.obtener_vigencia_activa.return_value = None
    parametrica = await cargar_parametrica_indicadores(repo, date(2026, 1, 1))
    assert parametrica.factor == Decimal("240000")


async def test_should_leer_mapa_congelado_when_ids_presentes() -> None:
    repo = AsyncMock()
    mapa: dict[str, object] = {}
    vigencias: dict[object, VigenciaParametro] = {}
    for codigo, valor in {**VALORES, CODIGO_INDICADORES_FACTOR: 200000}.items():
        vigencia = VigenciaParametro.crear(uuid4(), date(2015, 5, 26), valor)
        vigencia.id = uuid4()
        mapa[codigo] = vigencia.id
        vigencias[vigencia.id] = vigencia
    repo.buscar_vigencia_por_id.side_effect = lambda vigencia_id: vigencias.get(vigencia_id)
    parametrica = await cargar_parametrica_indicadores(
        repo,
        mapa_vigencias=mapa,  # type: ignore[arg-type]
    )
    assert parametrica.factor == Decimal("200000")
    repo.obtener_vigencia_activa.assert_not_called()
