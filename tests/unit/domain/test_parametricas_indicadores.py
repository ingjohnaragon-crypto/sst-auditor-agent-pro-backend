"""Paramétrica de factor y sentidos de indicadores."""

from decimal import Decimal

import pytest
from src.domain.exceptions.parametricas import ValorParametroInvalidoError
from src.domain.models.parametricas_indicadores import (
    CODIGO_INDICADORES_FACTOR,
    CODIGO_INDICADORES_SENTIDOS,
    ParametricaIndicadores,
)
from src.domain.services.calculos_estadisticos_sst import SentidoMeta


def test_should_usar_240000_when_desde_constantes() -> None:
    parametrica = ParametricaIndicadores.desde_constantes()
    assert parametrica.factor == Decimal("240000")
    assert SentidoMeta.MINIMIZAR in parametrica.sentidos_meta
    assert SentidoMeta.MAXIMIZAR in parametrica.sentidos_meta


def test_should_leer_factor_when_valores_validos() -> None:
    parametrica = ParametricaIndicadores.desde_valores(
        {
            CODIGO_INDICADORES_FACTOR: 200000,
            CODIGO_INDICADORES_SENTIDOS: ["MINIMIZAR"],
        }
    )
    assert parametrica.factor == Decimal("200000")
    assert parametrica.sentidos_meta == frozenset({SentidoMeta.MINIMIZAR})


def test_should_rechazar_factor_when_no_positivo() -> None:
    with pytest.raises(ValorParametroInvalidoError):
        ParametricaIndicadores.desde_valores(
            {
                CODIGO_INDICADORES_FACTOR: 0,
                CODIGO_INDICADORES_SENTIDOS: ["MINIMIZAR"],
            }
        )


def test_should_rechazar_factor_when_no_numerico() -> None:
    with pytest.raises(ValorParametroInvalidoError):
        ParametricaIndicadores.desde_valores(
            {
                CODIGO_INDICADORES_FACTOR: "abc",
                CODIGO_INDICADORES_SENTIDOS: ["MINIMIZAR"],
            }
        )


def test_should_rechazar_sentidos_when_lista_vacia() -> None:
    with pytest.raises(ValorParametroInvalidoError):
        ParametricaIndicadores.desde_valores(
            {
                CODIGO_INDICADORES_FACTOR: 240000,
                CODIGO_INDICADORES_SENTIDOS: [],
            }
        )


def test_should_rechazar_sentido_when_desconocido() -> None:
    with pytest.raises(ValorParametroInvalidoError):
        ParametricaIndicadores.desde_valores(
            {
                CODIGO_INDICADORES_FACTOR: 240000,
                CODIGO_INDICADORES_SENTIDOS: ["OTRO"],
            }
        )
