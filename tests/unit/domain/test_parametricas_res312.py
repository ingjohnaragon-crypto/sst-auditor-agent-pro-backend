"""Pruebas de pesos, perfiles y umbrales 0312 desde vigencia."""

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from src.application.services.cargar_mapa_perfil_estandares import (
    cargar_mapa_perfil_estandares,
)
from src.domain.exceptions.parametricas import ValorParametroInvalidoError
from src.domain.models.autoevaluacion import Autoevaluacion, ResultadoCalificacion
from src.domain.models.estandar_minimo import CicloPHVA, EstandarMinimo
from src.domain.models.parametricas_res312 import (
    CODIGO_RES312_PERFILES,
    CODIGO_RES312_PESOS,
    CODIGO_RES312_UMBRALES,
    UMBRALES_RES312_SEMILLA,
    ParametricaRes312,
)
from src.domain.services.motor_calificacion_res312 import calcular_cumplimiento_phva
from src.infrastructure.database.semillas.semilla_parametricas import (
    construir_perfiles_res312,
    construir_pesos_res312,
)


def _valores_semilla() -> dict[str, object]:
    return {
        CODIGO_RES312_PESOS: construir_pesos_res312(),
        CODIGO_RES312_PERFILES: construir_perfiles_res312(),
        CODIGO_RES312_UMBRALES: UMBRALES_RES312_SEMILLA,
    }


def _estandar(numeral: str, valor: str) -> EstandarMinimo:
    return EstandarMinimo(
        id=uuid4(),
        ciclo_phva=CicloPHVA.PLANEAR,
        numeral=numeral,
        descripcion="Ítem",
        valor_porcentual=Decimal(valor),
    )


def test_should_usar_peso_de_vigencia_when_calificar() -> None:
    parametrica = ParametricaRes312.desde_valores(_valores_semilla())
    estandar = _estandar("1.1.1", "9.99")
    auto = Autoevaluacion.crear(uuid4(), uuid4(), date(2026, 1, 1))
    cal = auto.calificar(
        estandar,
        ResultadoCalificacion.CUMPLE,
        peso=parametrica.peso_de(estandar),
    )
    assert cal.puntaje == Decimal("0.5")


def test_should_ignorar_catalogo_when_peso_viene_de_vigencia() -> None:
    valores = _valores_semilla()
    pesos = dict(construir_pesos_res312())
    pesos["1.1.1"] = 1.25
    valores[CODIGO_RES312_PESOS] = pesos
    parametrica = ParametricaRes312.desde_valores(valores)
    estandar = _estandar("1.1.1", "0.50")
    assert parametrica.peso_de(estandar) == Decimal("1.25")


def test_should_marcar_plan_when_umbral_vigente_es_mayor() -> None:
    valores = _valores_semilla()
    valores[CODIGO_RES312_UMBRALES] = {
        **UMBRALES_RES312_SEMILLA,
        "umbral_plan_mejora": 90,
    }
    parametrica = ParametricaRes312.desde_valores(valores)
    auto = Autoevaluacion.crear(uuid4(), uuid4(), date(2026, 1, 1))
    auto.calificar(_estandar("1.1.1", "85.00"), ResultadoCalificacion.CUMPLE)
    auto.finalizar(total_requerido=1, umbral_plan_mejora=parametrica.umbral_plan_mejora)
    assert auto.puntaje_total == Decimal("85.00")
    assert auto.requiere_plan_mejora is True


def test_should_devolver_umbral_vigente_en_cumplimiento() -> None:
    valores = _valores_semilla()
    valores[CODIGO_RES312_UMBRALES] = {
        **UMBRALES_RES312_SEMILLA,
        "umbral_plan_mejora": 90,
    }
    parametrica = ParametricaRes312.desde_valores(valores)
    estandar = _estandar("1.1.1", "50.00")
    auto = Autoevaluacion.crear(uuid4(), uuid4(), date(2026, 1, 1))
    auto.calificar(estandar, ResultadoCalificacion.CUMPLE, peso=Decimal("50.00"))
    resumen = calcular_cumplimiento_phva(
        [estandar],
        auto.calificaciones,
        "TABLA_60",
        frozenset(),
        parametrica.mapa_perfil.orden_fases_phva,
        puntaje_total_persistido=None,
        finalizada=False,
        parametrica=parametrica,
    )
    assert resumen.umbral_plan_mejora == Decimal("90")
    assert resumen.requiere_plan_mejora is True


def test_should_usar_respaldo_when_sin_vigencia() -> None:
    parametrica = ParametricaRes312.desde_respaldo(cargar_mapa_perfil_estandares())
    estandar = _estandar("1.1.1", "0.50")
    assert parametrica.peso_de(estandar) == Decimal("0.50")
    assert parametrica.umbral_plan_mejora == Decimal("85")


def test_should_rechazar_pesos_vacios() -> None:
    valores = _valores_semilla()
    valores[CODIGO_RES312_PESOS] = {}
    with pytest.raises(ValorParametroInvalidoError, match="res312.pesos"):
        ParametricaRes312.desde_valores(valores)


@pytest.mark.parametrize(
    ("clave", "valor", "mensaje"),
    [
        (CODIGO_RES312_PESOS, {"1.1.1": True}, "número"),
        (CODIGO_RES312_PESOS, {"": 1}, "numerales"),
        (CODIGO_RES312_PERFILES, [], "objeto"),
        (CODIGO_RES312_PERFILES, {"perfiles": {}}, "orden_fases"),
        (CODIGO_RES312_UMBRALES, [], "objeto"),
        (CODIGO_RES312_UMBRALES, {"umbral_plan_mejora": 85}, "critico"),
        (CODIGO_RES312_UMBRALES, {**UMBRALES_RES312_SEMILLA, "umbral_plan_mejora": "x"}, "número"),
    ],
)
def test_should_rechazar_valor_when_estructura_res312_invalida(
    clave: str, valor: object, mensaje: str
) -> None:
    valores = _valores_semilla()
    valores[clave] = valor
    with pytest.raises(ValorParametroInvalidoError, match=mensaje):
        ParametricaRes312.desde_valores(valores)
