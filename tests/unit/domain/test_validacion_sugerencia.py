"""Validación de ND/NE/NC, tipos de control y citas normativas."""

import pytest
from src.domain.exceptions.asistencia_riesgo import SugerenciaInvalidaError
from src.domain.models.gtc45 import ClasificacionPeligro, TipoControl
from src.domain.services.validacion_sugerencia import (
    CITA_DECRETO_1072_POR_DEFECTO,
    cita_por_clasificacion,
    extraer_objeto_json,
    validar_cita,
    validar_nd_ne_nc,
    validar_sugerencia_controles,
    validar_sugerencia_valoracion,
    validar_tipo_control,
)


def test_should_rechazar_nd_fuera_de_parametrica() -> None:
    with pytest.raises(SugerenciaInvalidaError, match="deficiencia"):
        validar_nd_ne_nc(7, 3, 25)


def test_should_rechazar_nd_no_entero() -> None:
    with pytest.raises(SugerenciaInvalidaError, match="enteros"):
        validar_nd_ne_nc(None, 3, 25)


def test_should_aceptar_nd_ne_nc_vigentes() -> None:
    assert validar_nd_ne_nc(6, 3, 25) == (6, 3, 25)


def test_should_rechazar_cita_inventada() -> None:
    with pytest.raises(SugerenciaInvalidaError, match="Artículo"):
        validar_cita("Decreto 1072 de 2015", "9.9.9.9", "texto inventado")


def test_should_usar_decreto_1072_cuando_categoria_sin_norma() -> None:
    cita = cita_por_clasificacion(ClasificacionPeligro.BIOLOGICO)
    assert cita.norma == CITA_DECRETO_1072_POR_DEFECTO.norma
    assert cita == CITA_DECRETO_1072_POR_DEFECTO


def test_should_rechazar_tipo_control_fuera_de_jerarquia() -> None:
    with pytest.raises(SugerenciaInvalidaError, match="Tipo de control"):
        validar_tipo_control("MAGICO")


def test_should_aceptar_tipo_control_de_jerarquia() -> None:
    assert validar_tipo_control("ingenieria") == TipoControl.INGENIERIA


def test_should_parsear_json_con_cerca_markdown() -> None:
    dato = extraer_objeto_json('```json\n{"nivel_deficiencia": 6}\n```')
    assert dato["nivel_deficiencia"] == 6


def test_should_rechazar_json_invalido() -> None:
    with pytest.raises(SugerenciaInvalidaError, match="JSON"):
        extraer_objeto_json("no-json")


def test_should_exigir_justificacion_en_valoracion() -> None:
    with pytest.raises(SugerenciaInvalidaError, match="justificación"):
        validar_sugerencia_valoracion(
            {
                "nivel_deficiencia": 6,
                "nivel_exposicion": 3,
                "nivel_consecuencia": 25,
                "justificacion": "  ",
            }
        )


def test_should_completar_cita_por_defecto_si_falta() -> None:
    controles, cita = validar_sugerencia_controles(
        {"controles": [{"tipo": "EPP", "descripcion": "Protección auditiva"}]},
        ClasificacionPeligro.FISICO,
    )
    assert controles[0][0] == TipoControl.EPP
    assert cita.norma == "Decreto 1072 de 2015"
