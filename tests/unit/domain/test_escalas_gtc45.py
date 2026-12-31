"""Pruebas de escalas GTC 45 desde vigencia o constantes."""

from uuid import uuid4

import pytest
from src.domain.exceptions.matriz_riesgo import ValorGtcInvalidoError
from src.domain.exceptions.parametricas import ValorParametroInvalidoError
from src.domain.models.escalas_gtc45 import (
    BANDAS_NP_SEMILLA,
    CODIGO_GTC45_BANDAS_NP,
    CODIGO_GTC45_NC,
    CODIGO_GTC45_ND,
    CODIGO_GTC45_NE,
    CODIGO_GTC45_UMBRALES_NR,
    UMBRALES_NR_SEMILLA,
    EscalasGtc45,
)
from src.domain.models.evaluacion_riesgo import EvaluacionRiesgo
from src.domain.models.gtc45 import InterpretacionNR


def _valores_semilla() -> dict[str, object]:
    return {
        CODIGO_GTC45_ND: [10, 6, 2, 0],
        CODIGO_GTC45_NE: [4, 3, 2, 1],
        CODIGO_GTC45_NC: [100, 60, 25, 10],
        CODIGO_GTC45_BANDAS_NP: list(BANDAS_NP_SEMILLA),
        CODIGO_GTC45_UMBRALES_NR: UMBRALES_NR_SEMILLA,
    }


def test_should_coincidir_con_motor_actual_when_semilla() -> None:
    escalas = EscalasGtc45.desde_valores(_valores_semilla())
    ev = EvaluacionRiesgo.crear(uuid4(), 10, 4, 100, escalas=escalas)
    assert ev.nivel_probabilidad == 40
    assert ev.nivel_riesgo == 4000
    assert ev.interpretacion_nr == InterpretacionNR.I


def test_should_aceptar_nd_nuevo_when_vigencia_lo_incluye() -> None:
    valores = _valores_semilla()
    valores[CODIGO_GTC45_ND] = [10, 6, 5, 2, 0]
    escalas = EscalasGtc45.desde_valores(valores)
    ev = EvaluacionRiesgo.crear(uuid4(), 5, 2, 10, escalas=escalas)
    assert ev.nivel_deficiencia == 5
    with pytest.raises(ValorGtcInvalidoError, match="deficiencia"):
        EvaluacionRiesgo.crear(uuid4(), 5, 2, 10)


def test_should_ignorar_constante_when_calculo_usa_vigencia(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("src.domain.models.gtc45.ND_VALIDOS", frozenset({99}))
    escalas = EscalasGtc45.desde_valores(_valores_semilla())
    ev = EvaluacionRiesgo.crear(uuid4(), 10, 4, 100, escalas=escalas)
    assert ev.nivel_riesgo == 4000
    with pytest.raises(ValorGtcInvalidoError, match="deficiencia"):
        EvaluacionRiesgo.crear(uuid4(), 99, 4, 100, escalas=escalas)


def test_should_rechazar_lista_vacia_when_nd_invalido() -> None:
    valores = _valores_semilla()
    valores[CODIGO_GTC45_ND] = []
    with pytest.raises(ValorParametroInvalidoError, match="gtc45.nd"):
        EscalasGtc45.desde_valores(valores)


def test_should_rechazar_rango_invertido_when_umbral_nr() -> None:
    valores = _valores_semilla()
    valores[CODIGO_GTC45_UMBRALES_NR] = {
        "rangos": [{"interpretacion": "I", "minimo": 10, "maximo": 1}],
        "aceptabilidad": {"I": "NO_ACEPTABLE"},
    }
    with pytest.raises(ValorParametroInvalidoError, match="invertido"):
        EscalasGtc45.desde_valores(valores)


def test_should_usar_respaldo_when_desde_constantes() -> None:
    escalas = EscalasGtc45.desde_constantes()
    assert escalas.nd == frozenset({10, 6, 2, 0})
    assert escalas.interpretar_nr(0) == InterpretacionNR.IV


@pytest.mark.parametrize(
    ("clave", "valor", "mensaje"),
    [
        (CODIGO_GTC45_ND, [True], "enteros"),
        (CODIGO_GTC45_BANDAS_NP, "x", "lista no vacía"),
        (CODIGO_GTC45_BANDAS_NP, ["MUY_ALTO"], "objeto"),
        (CODIGO_GTC45_BANDAS_NP, [{"codigo": "", "minimo": 0, "maximo": 1}], "código"),
        (CODIGO_GTC45_UMBRALES_NR, [], "objeto"),
        (
            CODIGO_GTC45_UMBRALES_NR,
            {"rangos": [], "aceptabilidad": {"I": "ACEPTABLE"}},
            "rangos",
        ),
        (
            CODIGO_GTC45_UMBRALES_NR,
            {"rangos": [{"interpretacion": "I", "minimo": 1, "maximo": 2}], "aceptabilidad": {}},
            "aceptabilidad",
        ),
        (
            CODIGO_GTC45_UMBRALES_NR,
            {
                "rangos": ["I"],
                "aceptabilidad": {"I": "NO_ACEPTABLE"},
            },
            "objeto",
        ),
        (
            CODIGO_GTC45_UMBRALES_NR,
            {
                "rangos": [{"interpretacion": "Z", "minimo": 1, "maximo": 2}],
                "aceptabilidad": {"I": "NO_ACEPTABLE"},
            },
            "Interpretación",
        ),
        (
            CODIGO_GTC45_UMBRALES_NR,
            {
                "rangos": [{"interpretacion": "I", "minimo": 1, "maximo": 2}],
                "aceptabilidad": {"I": "RARO"},
            },
            "Aceptabilidad",
        ),
        (
            CODIGO_GTC45_BANDAS_NP,
            [{"codigo": "BAJO", "minimo": True, "maximo": 4}],
            "enteros",
        ),
        (
            CODIGO_GTC45_BANDAS_NP,
            [{"codigo": "BAJO", "minimo": 0, "maximo": "4"}],
            "enteros",
        ),
    ],
)
def test_should_rechazar_valor_when_estructura_invalida(
    clave: str, valor: object, mensaje: str
) -> None:
    valores = _valores_semilla()
    valores[clave] = valor
    with pytest.raises(ValorParametroInvalidoError, match=mensaje):
        EscalasGtc45.desde_valores(valores)


def test_should_lanzar_when_nr_fuera_de_rangos_de_vigencia() -> None:
    escalas = EscalasGtc45.desde_constantes()
    with pytest.raises(ValorGtcInvalidoError, match="tabla A.3"):
        escalas.interpretar_nr(21)


def test_should_lanzar_when_falta_aceptabilidad() -> None:
    valores = _valores_semilla()
    valores[CODIGO_GTC45_UMBRALES_NR] = {
        "rangos": [{"interpretacion": "I", "minimo": 600, "maximo": 4000}],
        "aceptabilidad": {"II": "ACEPTABLE"},
    }
    escalas = EscalasGtc45.desde_valores(valores)
    with pytest.raises(ValorGtcInvalidoError, match="aceptabilidad"):
        escalas.aceptabilidad_de(InterpretacionNR.I)
