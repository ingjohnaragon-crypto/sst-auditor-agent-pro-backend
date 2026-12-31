"""Carga de paramétrica 0312 desde el repositorio o el respaldo."""

from datetime import date
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

from src.application.services.cargar_parametrica_res312 import cargar_parametrica_res312
from src.domain.models.parametricas_res312 import (
    CODIGO_RES312_PERFILES,
    CODIGO_RES312_PESOS,
    CODIGO_RES312_UMBRALES,
    UMBRALES_RES312_SEMILLA,
)
from src.domain.models.parametro_normativo import ParametroNormativo
from src.domain.models.vigencia_parametro import VigenciaParametro
from src.infrastructure.database.semillas.semilla_parametricas import (
    construir_perfiles_res312,
    construir_pesos_res312,
)

VALORES = {
    CODIGO_RES312_PESOS: construir_pesos_res312(),
    CODIGO_RES312_PERFILES: construir_perfiles_res312(),
    CODIGO_RES312_UMBRALES: UMBRALES_RES312_SEMILLA,
}


async def test_should_usar_respaldo_when_repositorio_ausente() -> None:
    parametrica = await cargar_parametrica_res312(None)
    assert parametrica.umbral_plan_mejora == 85
    assert parametrica.pesos == {}


async def test_should_usar_respaldo_when_falta_parametro() -> None:
    repo = AsyncMock()
    repo.buscar_por_codigo.return_value = None
    parametrica = await cargar_parametrica_res312(repo, date(2026, 1, 1))
    assert parametrica.pesos == {}


async def test_should_leer_vigencia_when_tres_codigos_activos() -> None:
    repo = AsyncMock()
    parametros: dict[str, ParametroNormativo] = {}
    vigencias: dict[object, VigenciaParametro] = {}
    for codigo, valor in VALORES.items():
        parametro = ParametroNormativo.crear(codigo, "RES312", codigo)
        parametro.id = uuid4()
        parametros[codigo] = parametro
        vigencias[parametro.id] = VigenciaParametro.crear(parametro.id, date(2019, 1, 1), valor)

    repo.buscar_por_codigo.side_effect = lambda codigo: parametros.get(codigo)
    repo.obtener_vigencia_activa.side_effect = lambda parametro_id, fecha: vigencias.get(
        parametro_id
    )
    parametrica = await cargar_parametrica_res312(repo, date(2026, 6, 1))
    assert parametrica.pesos["1.1.1"] == Decimal("0.5")
    assert parametrica.umbral_plan_mejora == Decimal("85")


async def test_should_usar_respaldo_when_no_hay_vigencia_res312() -> None:
    repo = AsyncMock()
    parametro = ParametroNormativo.crear(CODIGO_RES312_PESOS, "RES312", "Pesos")
    parametro.id = uuid4()
    repo.buscar_por_codigo.return_value = parametro
    repo.obtener_vigencia_activa.return_value = None
    parametrica = await cargar_parametrica_res312(repo, date(2026, 1, 1))
    assert parametrica.pesos == {}


async def test_should_leer_mapa_congelado_when_ids_presentes() -> None:
    repo = AsyncMock()
    mapa: dict[str, object] = {}
    vigencias: dict[object, VigenciaParametro] = {}
    for codigo, valor in VALORES.items():
        vigencia = VigenciaParametro.crear(uuid4(), date(2019, 1, 1), valor)
        vigencia.id = uuid4()
        mapa[codigo] = vigencia.id
        vigencias[vigencia.id] = vigencia
    repo.buscar_vigencia_por_id.side_effect = lambda vigencia_id: vigencias.get(vigencia_id)
    parametrica = await cargar_parametrica_res312(repo, mapa_vigencias=mapa)  # type: ignore[arg-type]
    assert parametrica.umbral_plan_mejora == Decimal("85")
    repo.obtener_vigencia_activa.assert_not_called()
