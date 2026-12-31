"""Pruebas de validación del JSON de una vigencia."""

import pytest
from src.domain.exceptions.parametricas import ValorParametroInvalidoError
from src.domain.services.validacion_valor_parametro import validar_valor_parametro


def test_should_aceptar_nd_de_semilla() -> None:
    assert validar_valor_parametro("gtc45.nd", [10, 6, 2, 0]) == [10, 6, 2, 0]


def test_should_rechazar_nd_vacio() -> None:
    with pytest.raises(ValorParametroInvalidoError):
        validar_valor_parametro("gtc45.nd", [])


def test_should_rechazar_pesos_que_no_suman_cien() -> None:
    with pytest.raises(ValorParametroInvalidoError, match="sumar 100"):
        validar_valor_parametro("res312.pesos", {"1.1.1": 50})


def test_should_aceptar_pesos_que_suman_cien() -> None:
    valor = {"1.1.1": 40, "1.1.2": 60}
    assert validar_valor_parametro("res312.pesos", valor) == valor


def test_should_rechazar_factor_no_positivo() -> None:
    with pytest.raises(ValorParametroInvalidoError):
        validar_valor_parametro("indicadores.factor", 0)


def test_should_rechazar_codigo_desconocido() -> None:
    with pytest.raises(ValorParametroInvalidoError):
        validar_valor_parametro("otra.clave", {"x": 1})


def test_should_aceptar_perfiles_con_fallback() -> None:
    valor = {
        "orden_fases_phva": ["PLANEAR"],
        "perfiles": {
            "TABLA_60": {
                "prioridad": 1,
                "regla": {"fallback": True},
                "numerales_no_aplican": [],
            }
        },
    }
    assert validar_valor_parametro("res312.perfiles", valor) == valor
