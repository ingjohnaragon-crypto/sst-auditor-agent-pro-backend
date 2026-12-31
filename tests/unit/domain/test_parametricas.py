"""Pruebas de dominio de parámetros normativos y vigencias."""

from datetime import date
from uuid import uuid4

import pytest
from src.domain.exceptions.parametricas import (
    DatosParametroInvalidosError,
    ParametroNoEncontradoError,
    ValorParametroInvalidoError,
    VigenciaAbiertaDuplicadaError,
    VigenciaDesdeInvalidaError,
    VigenciaEnUsoError,
    VigenciaNoEncontradaError,
    VigenciaSolapadaError,
)
from src.domain.models.parametro_normativo import ParametroNormativo
from src.domain.models.vigencia_parametro import (
    VigenciaParametro,
    intervalos_se_solapan,
    validar_conjunto_vigencias,
)


def _parametro() -> ParametroNormativo:
    return ParametroNormativo.crear(
        codigo="gtc45.nd",
        norma_origen="GTC45",
        nombre="Niveles de deficiencia",
    )


def _vigencia(
    parametro_id,
    desde: date,
    hasta: date | None = None,
    valor: object | None = None,
) -> VigenciaParametro:
    return VigenciaParametro.crear(
        parametro_id=parametro_id,
        vigencia_desde=desde,
        vigencia_hasta=hasta,
        valor=valor if valor is not None else [10, 6, 2, 0],
    )


def test_should_crear_parametro_con_codigo_normalizado() -> None:
    parametro = ParametroNormativo.crear(
        codigo="  GTC45.ND  ",
        norma_origen="gtc45",
        nombre="  Niveles de deficiencia ",
    )
    assert parametro.codigo == "gtc45.nd"
    assert parametro.norma_origen == "GTC45"
    assert parametro.nombre == "Niveles de deficiencia"


def test_should_rechazar_codigo_de_parametro_invalido() -> None:
    with pytest.raises(DatosParametroInvalidosError):
        ParametroNormativo.crear(codigo="GTC45", norma_origen="GTC45", nombre="ND")


def test_should_rechazar_norma_desconocida() -> None:
    with pytest.raises(DatosParametroInvalidosError):
        ParametroNormativo.crear(codigo="gtc45.nd", norma_origen="ISO", nombre="ND")


def test_should_rechazar_vigencia_hasta_anterior_a_desde() -> None:
    with pytest.raises(DatosParametroInvalidosError):
        _vigencia(uuid4(), date(2026, 2, 1), date(2026, 1, 1))


def test_should_rechazar_valor_nulo() -> None:
    with pytest.raises(ValorParametroInvalidoError):
        VigenciaParametro.crear(
            parametro_id=uuid4(),
            vigencia_desde=date(2026, 1, 1),
            valor=None,
        )


def test_should_detectar_solape_de_intervalos_cerrados() -> None:
    assert intervalos_se_solapan(
        date(2026, 1, 1),
        date(2026, 6, 30),
        date(2026, 6, 30),
        date(2026, 12, 31),
    )
    assert not intervalos_se_solapan(
        date(2026, 1, 1),
        date(2026, 6, 30),
        date(2026, 7, 1),
        date(2026, 12, 31),
    )


def test_should_detectar_solape_con_vigencia_abierta() -> None:
    assert intervalos_se_solapan(
        date(2026, 1, 1),
        None,
        date(2026, 6, 1),
        date(2026, 6, 30),
    )
    assert not intervalos_se_solapan(
        date(2026, 7, 1),
        None,
        date(2026, 1, 1),
        date(2026, 6, 30),
    )


def test_should_rechazar_dos_vigencias_solapadas_del_mismo_parametro() -> None:
    parametro_id = uuid4()
    existentes = [_vigencia(parametro_id, date(2026, 1, 1), date(2026, 6, 30))]
    nueva = _vigencia(parametro_id, date(2026, 6, 1), None)
    with pytest.raises(VigenciaSolapadaError):
        validar_conjunto_vigencias(existentes, nueva)


def test_should_rechazar_segunda_vigencia_abierta() -> None:
    parametro_id = uuid4()
    existentes = [_vigencia(parametro_id, date(2026, 1, 1), None)]
    nueva = _vigencia(parametro_id, date(2027, 1, 1), None)
    with pytest.raises(VigenciaAbiertaDuplicadaError):
        validar_conjunto_vigencias(existentes, nueva)


def test_should_aceptar_vigencias_consecutivas_sin_solape() -> None:
    parametro_id = uuid4()
    existentes = [_vigencia(parametro_id, date(2026, 1, 1), date(2026, 6, 30))]
    nueva = _vigencia(parametro_id, date(2026, 7, 1), None)
    validar_conjunto_vigencias(existentes, nueva)


def test_should_impedir_mutar_valor_si_la_vigencia_esta_en_uso() -> None:
    vigencia = _vigencia(uuid4(), date(2026, 1, 1), None)
    vigencia.marcar_usada()
    with pytest.raises(VigenciaEnUsoError):
        vigencia.actualizar_valor([10, 6, 2])


def test_should_permitir_mutar_valor_si_la_vigencia_no_esta_en_uso() -> None:
    vigencia = _vigencia(uuid4(), date(2026, 1, 1), None)
    vigencia.actualizar_valor([10, 6])
    assert vigencia.valor == [10, 6]


def test_should_cerrar_vigencia_el_dia_anterior_a_la_nueva() -> None:
    vigencia = _vigencia(uuid4(), date(2026, 1, 1), None)
    vigencia.cerrar_para_publicar(date(2026, 7, 1))
    assert vigencia.vigencia_hasta == date(2026, 6, 30)
    assert vigencia.esta_abierta is False


def test_should_rechazar_publicacion_si_desde_no_es_posterior() -> None:
    vigencia = _vigencia(uuid4(), date(2026, 1, 1), None)
    with pytest.raises(VigenciaDesdeInvalidaError):
        vigencia.cerrar_para_publicar(date(2026, 1, 1))


def test_should_indicar_si_la_vigencia_cubre_una_fecha() -> None:
    vigencia = _vigencia(uuid4(), date(2026, 1, 1), date(2026, 6, 30))
    assert vigencia.cubre(date(2026, 1, 1))
    assert vigencia.cubre(date(2026, 6, 30))
    assert not vigencia.cubre(date(2025, 12, 31))
    assert not vigencia.cubre(date(2026, 7, 1))
    abierta = _vigencia(uuid4(), date(2026, 7, 1), None)
    assert abierta.cubre(date(2026, 12, 31))


def test_should_rechazar_nombre_vacio_del_parametro() -> None:
    with pytest.raises(DatosParametroInvalidosError):
        ParametroNormativo.crear(codigo="gtc45.nd", norma_origen="GTC45", nombre="  ")


def test_should_rechazar_actualizar_valor_nulo() -> None:
    vigencia = _vigencia(uuid4(), date(2026, 1, 1), None)
    with pytest.raises(ValorParametroInvalidoError):
        vigencia.actualizar_valor(None)


def test_should_rechazar_cerrar_una_vigencia_ya_cerrada() -> None:
    vigencia = _vigencia(uuid4(), date(2026, 1, 1), date(2026, 6, 30))
    with pytest.raises(DatosParametroInvalidosError):
        vigencia.cerrar_para_publicar(date(2026, 7, 1))


def test_should_exponer_codigos_de_no_encontrado() -> None:
    assert ParametroNoEncontradoError().code == "PARAMETRO_NO_ENCONTRADO"
    assert VigenciaNoEncontradaError().http_status == 404


def test_should_conservar_identidad_al_crear_vigencia() -> None:
    parametro = _parametro()
    parametro.id = uuid4()
    vigencia = _vigencia(parametro.id, date(2026, 1, 1), None)
    assert vigencia.parametro_id == parametro.id
    assert vigencia.esta_abierta is True
    assert vigencia.usada is False
