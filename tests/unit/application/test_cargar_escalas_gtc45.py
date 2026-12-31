"""Carga de escalas GTC 45 desde el repositorio de paramétricas."""

from datetime import date
from unittest.mock import AsyncMock
from uuid import uuid4

from src.application.services.cargar_escalas_gtc45 import cargar_escalas_gtc45
from src.domain.models.escalas_gtc45 import (
    BANDAS_NP_SEMILLA,
    CODIGO_GTC45_BANDAS_NP,
    CODIGO_GTC45_NC,
    CODIGO_GTC45_ND,
    CODIGO_GTC45_NE,
    CODIGO_GTC45_UMBRALES_NR,
    UMBRALES_NR_SEMILLA,
)
from src.domain.models.parametro_normativo import ParametroNormativo
from src.domain.models.vigencia_parametro import VigenciaParametro

VALORES = {
    CODIGO_GTC45_ND: [10, 6, 2, 0],
    CODIGO_GTC45_NE: [4, 3, 2, 1],
    CODIGO_GTC45_NC: [100, 60, 25, 10],
    CODIGO_GTC45_BANDAS_NP: list(BANDAS_NP_SEMILLA),
    CODIGO_GTC45_UMBRALES_NR: UMBRALES_NR_SEMILLA,
}


async def test_should_usar_constantes_when_repositorio_ausente() -> None:
    escalas = await cargar_escalas_gtc45(None)
    assert 0 in escalas.nd


async def test_should_usar_constantes_when_falta_parametro() -> None:
    repo = AsyncMock()
    repo.buscar_por_codigo.return_value = None
    escalas = await cargar_escalas_gtc45(repo, date(2026, 1, 1))
    assert escalas.ne == frozenset({4, 3, 2, 1})


async def test_should_leer_vigencia_when_cinco_codigos_activos() -> None:
    repo = AsyncMock()
    parametros: dict[str, ParametroNormativo] = {}
    vigencias: dict[object, VigenciaParametro] = {}
    for codigo, valor in VALORES.items():
        parametro = ParametroNormativo.crear(codigo, "GTC45", codigo)
        parametro.id = uuid4()
        parametros[codigo] = parametro
        vigencia = VigenciaParametro.crear(parametro.id, date(2012, 1, 1), valor)
        vigencia.id = uuid4()
        vigencias[parametro.id] = vigencia

    async def buscar(codigo: str) -> ParametroNormativo | None:
        return parametros.get(codigo)

    async def activa(parametro_id: object, fecha: date) -> VigenciaParametro | None:
        return vigencias.get(parametro_id)

    repo.buscar_por_codigo.side_effect = buscar
    repo.obtener_vigencia_activa.side_effect = activa

    escalas = await cargar_escalas_gtc45(repo, date(2026, 6, 1))
    assert escalas.nd == frozenset({10, 6, 2, 0})
    assert escalas.nc == frozenset({100, 60, 25, 10})


async def test_should_usar_constantes_when_no_hay_vigencia_activa() -> None:
    repo = AsyncMock()
    parametro = ParametroNormativo.crear(CODIGO_GTC45_ND, "GTC45", "ND")
    parametro.id = uuid4()
    repo.buscar_por_codigo.return_value = parametro
    repo.obtener_vigencia_activa.return_value = None
    escalas = await cargar_escalas_gtc45(repo, date(2026, 1, 1))
    assert 10 in escalas.nd


async def test_should_usar_constantes_when_parametro_sin_id() -> None:
    repo = AsyncMock()
    repo.buscar_por_codigo.return_value = ParametroNormativo.crear(CODIGO_GTC45_ND, "GTC45", "ND")
    escalas = await cargar_escalas_gtc45(repo)
    assert 4 in escalas.ne


async def test_should_leer_mapa_congelado_when_ids_gtc45() -> None:
    repo = AsyncMock()
    mapa: dict[str, object] = {}
    vigencias: dict[object, VigenciaParametro] = {}
    for codigo, valor in VALORES.items():
        vigencia = VigenciaParametro.crear(uuid4(), date(2012, 1, 1), valor)
        vigencia.id = uuid4()
        mapa[codigo] = vigencia.id
        vigencias[vigencia.id] = vigencia
    repo.buscar_vigencia_por_id.side_effect = lambda vigencia_id: vigencias.get(vigencia_id)
    escalas = await cargar_escalas_gtc45(repo, mapa_vigencias=mapa)  # type: ignore[arg-type]
    assert 10 in escalas.nd
    repo.obtener_vigencia_activa.assert_not_called()
