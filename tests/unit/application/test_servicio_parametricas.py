"""Pruebas unitarias del servicio de paramétricas."""

from datetime import date
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from src.application.dto.parametricas import SolicitudPublicarVigencia
from src.application.services.servicio_parametricas import ServicioParametricas
from src.domain.exceptions.parametricas import (
    ParametroNoEncontradoError,
    ValorParametroInvalidoError,
    VigenciaNoEncontradaError,
)
from src.domain.models.parametro_normativo import ParametroNormativo
from src.domain.models.vigencia_parametro import VigenciaParametro


def _parametro() -> ParametroNormativo:
    parametro = ParametroNormativo.crear("gtc45.nd", "GTC45", "Niveles de deficiencia")
    parametro.id = uuid4()
    return parametro


def _vigencia(parametro: ParametroNormativo) -> VigenciaParametro:
    assert parametro.id is not None
    vigencia = VigenciaParametro.crear(parametro.id, date(2012, 1, 1), [10, 6, 2, 0])
    vigencia.id = uuid4()
    return vigencia


async def test_should_lanzar_si_el_parametro_no_existe() -> None:
    repo = AsyncMock()
    repo.buscar_por_codigo.return_value = None
    servicio = ServicioParametricas(repo)

    with pytest.raises(ParametroNoEncontradoError):
        await servicio.obtener("gtc45.nd")


async def test_should_listar_vigentes_de_gtc45() -> None:
    parametro = _parametro()
    vigencia = _vigencia(parametro)
    repo = AsyncMock()
    repo.listar_por_norma.return_value = [parametro]
    repo.obtener_vigencia_activa.return_value = vigencia
    servicio = ServicioParametricas(repo)

    resultado = await servicio.listar_vigentes("GTC45")

    assert len(resultado) == 1
    assert resultado[0].codigo == "gtc45.nd"
    assert resultado[0].vigencia_id == vigencia.id


async def test_should_publicar_vigencia_valida() -> None:
    parametro = _parametro()
    publicada = _vigencia(parametro)
    publicada.vigencia_desde = date(2027, 1, 1)
    repo = AsyncMock()
    repo.buscar_por_codigo.return_value = parametro
    repo.publicar.return_value = publicada
    servicio = ServicioParametricas(repo)
    usuario_id = uuid4()

    respuesta = await servicio.publicar(
        "gtc45.nd",
        SolicitudPublicarVigencia(vigencia_desde=date(2027, 1, 1), valor=[10, 6, 2, 0]),
        usuario_id,
    )

    assert respuesta.codigo == "gtc45.nd"
    repo.publicar.assert_awaited_once()


async def test_should_rechazar_publicacion_con_valor_invalido() -> None:
    parametro = _parametro()
    repo = AsyncMock()
    repo.buscar_por_codigo.return_value = parametro
    servicio = ServicioParametricas(repo)

    with pytest.raises(ValorParametroInvalidoError):
        await servicio.publicar(
            "gtc45.nd",
            SolicitudPublicarVigencia(vigencia_desde=date(2027, 1, 1), valor=[]),
            uuid4(),
        )
    repo.publicar.assert_not_called()


async def test_should_lanzar_si_la_vigencia_no_pertenece_al_parametro() -> None:
    parametro = _parametro()
    otra = _vigencia(parametro)
    otra.parametro_id = uuid4()
    repo = AsyncMock()
    repo.buscar_por_codigo.return_value = parametro
    repo.buscar_vigencia_por_id.return_value = otra
    servicio = ServicioParametricas(repo)

    with pytest.raises(VigenciaNoEncontradaError):
        await servicio.obtener_vigencia("gtc45.nd", otra.id or uuid4())


async def test_should_devolver_impacto_en_cero_si_no_hay_vigencia_abierta() -> None:
    parametro = _parametro()
    repo = AsyncMock()
    repo.buscar_por_codigo.return_value = parametro
    repo.listar_historial.return_value = []
    servicio = ServicioParametricas(repo)

    impacto = await servicio.impacto("gtc45.nd")

    assert impacto.vigencia_id is None
    assert impacto.evaluaciones_riesgo == 0
