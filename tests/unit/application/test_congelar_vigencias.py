"""Captura y detalle del mapa de vigencias congeladas."""

from datetime import date
from unittest.mock import AsyncMock
from uuid import uuid4

from src.application.services.congelar_vigencias import (
    capturar_mapa_vigencias,
    detalle_vigencias,
    marcar_usos,
)
from src.domain.models.parametro_normativo import ParametroNormativo
from src.domain.models.vigencia_parametro import VigenciaParametro

CODIGOS = ("res312.pesos", "res312.umbrales")


def _parametro(codigo: str) -> ParametroNormativo:
    parametro = ParametroNormativo.crear(codigo=codigo, norma_origen="RES312", nombre=codigo)
    parametro.id = uuid4()
    return parametro


def _vigencia(parametro_id: object) -> VigenciaParametro:
    vigencia = VigenciaParametro.crear(
        parametro_id=parametro_id,  # type: ignore[arg-type]
        vigencia_desde=date(2019, 1, 1),
        valor={"umbral_plan_mejora": 85},
    )
    vigencia.id = uuid4()
    return vigencia


async def test_should_devolver_mapa_vacio_when_repositorio_ausente() -> None:
    mapa = await capturar_mapa_vigencias(None, CODIGOS, date(2026, 1, 1))
    assert mapa == {}


async def test_should_capturar_ids_when_vigencias_activas() -> None:
    repo = AsyncMock()
    pesos = _parametro("res312.pesos")
    umbrales = _parametro("res312.umbrales")
    vigencia_pesos = _vigencia(pesos.id)
    vigencia_umbrales = _vigencia(umbrales.id)
    repo.buscar_por_codigo.side_effect = lambda codigo: {
        "res312.pesos": pesos,
        "res312.umbrales": umbrales,
    }[codigo]
    repo.obtener_vigencia_activa.side_effect = lambda parametro_id, _fecha: {
        pesos.id: vigencia_pesos,
        umbrales.id: vigencia_umbrales,
    }[parametro_id]
    mapa = await capturar_mapa_vigencias(repo, CODIGOS, date(2026, 7, 17))
    assert mapa["res312.pesos"] == vigencia_pesos.id
    assert mapa["res312.umbrales"] == vigencia_umbrales.id


async def test_should_devolver_mapa_vacio_when_falta_vigencia() -> None:
    repo = AsyncMock()
    repo.buscar_por_codigo.return_value = None
    mapa = await capturar_mapa_vigencias(repo, CODIGOS, date(2026, 1, 1))
    assert mapa == {}


async def test_should_marcar_cada_vigencia_when_mapa_capturado() -> None:
    repo = AsyncMock()
    vigencia_id = uuid4()
    await marcar_usos(repo, {"res312.pesos": vigencia_id})
    repo.marcar_uso.assert_awaited_once_with(vigencia_id)


async def test_should_omitir_marca_when_repositorio_ausente() -> None:
    await marcar_usos(None, {"res312.pesos": uuid4()})


async def test_should_exponer_fechas_when_detalle_de_mapa() -> None:
    repo = AsyncMock()
    parametro = _parametro("res312.pesos")
    vigencia = _vigencia(parametro.id)
    repo.buscar_vigencia_por_id.return_value = vigencia
    detalle = await detalle_vigencias(repo, {"res312.pesos": vigencia.id})
    assert len(detalle) == 1
    assert detalle[0].codigo == "res312.pesos"
    assert detalle[0].vigencia_desde == date(2019, 1, 1)
    assert detalle[0].vigencia_hasta is None


async def test_should_devolver_detalle_vacio_when_mapa_vacio() -> None:
    assert await detalle_vigencias(AsyncMock(), {}) == []
    assert await detalle_vigencias(None, {"res312.pesos": uuid4()}) == []
