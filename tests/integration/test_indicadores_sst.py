"""Contrato HTTP de indicadores de accidentalidad. No reimplementa las fórmulas."""

from decimal import Decimal
from uuid import uuid4

from httpx import AsyncClient
from src.domain.services.calculos_estadisticos_sst import (
    ResultadoMetaAnual,
    SentidoMeta,
    calcular_tasa_frecuencia,
    calcular_tasa_severidad,
    comparar_meta_anual,
    proyectar_valor_anual,
)

from tests.integration.conftest import UsuariosSemilla
from tests.integration.helpers_auth import bearer, obtener_token

_EMPRESA = {
    "razon_social": "Empresa Indicadores SA",
    "nit": "901247000-1",
    "actividad_economica": "Manufactura",
    "nivel_riesgo_arl": "III",
    "numero_trabajadores": 20,
}

_HORAS = Decimal("240000")


def _assert_error(body: dict[str, object], codigo: str) -> None:
    assert body["exito"] is False
    assert body["codigo"] == codigo


def _entrada(**extra: object) -> dict[str, object]:
    datos: dict[str, object] = {
        "numero_accidentes": 2,
        "dias_incapacidad": 1,
        "dias_cargados": 1,
        "horas_trabajadas": "240000",
        "periodos_transcurridos": 6,
        "periodos_totales": 12,
        "meta_frecuencia": "5",
        "sentido_frecuencia": "MINIMIZAR",
        "meta_severidad": "0",
        "sentido_severidad": "MINIMIZAR",
    }
    datos.update(extra)
    return datos


def _esperado() -> tuple[Decimal, Decimal, ResultadoMetaAnual, ResultadoMetaAnual]:
    tasa_frecuencia = calcular_tasa_frecuencia(2, _HORAS)
    tasa_severidad = calcular_tasa_severidad(1, 1, _HORAS)
    meta_frecuencia = comparar_meta_anual(
        proyectar_valor_anual(tasa_frecuencia, 6, 12),
        Decimal("5"),
        SentidoMeta.MINIMIZAR,
    )
    meta_severidad = comparar_meta_anual(
        proyectar_valor_anual(tasa_severidad, 6, 12),
        Decimal("0"),
        SentidoMeta.MINIMIZAR,
    )
    return tasa_frecuencia, tasa_severidad, meta_frecuencia, meta_severidad


def _assert_tasas(body: dict[str, object]) -> None:
    tasa_frecuencia, tasa_severidad, meta_frecuencia, meta_severidad = _esperado()
    assert Decimal(str(body["tasa_frecuencia"])) == tasa_frecuencia
    assert Decimal(str(body["tasa_severidad"])) == tasa_severidad
    assert Decimal(str(body["frecuencia_proyectada"])) == meta_frecuencia.valor_proyectado
    assert Decimal(str(body["severidad_proyectada"])) == meta_severidad.valor_proyectado
    frecuencia = body["frecuencia"]
    severidad = body["severidad"]
    assert isinstance(frecuencia, dict)
    assert isinstance(severidad, dict)
    assert frecuencia["cumplida"] is meta_frecuencia.cumplida
    assert frecuencia["sentido"] == "MINIMIZAR"
    assert Decimal(str(frecuencia["desviacion_absoluta"])) == meta_frecuencia.desviacion_absoluta
    assert severidad["desviacion_porcentual"] is None


async def _crear_empresa(cliente: AsyncClient, headers: dict[str, str], nit: str) -> str:
    payload = {**_EMPRESA, "nit": nit}
    creada = await cliente.post("/api/v1/empresas", headers=headers, json=payload)
    assert creada.status_code == 201, creada.text
    return str(creada.json()["id"])


async def test_should_calcular_sin_persistir_when_escritor(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    token = await obtener_token(cliente_async, usuarios_semilla)
    headers = bearer(token)
    empresa_id = await _crear_empresa(cliente_async, headers, "901247000-1")

    calculo = await cliente_async.post(
        f"/api/v1/empresas/{empresa_id}/indicadores/calcular",
        headers=headers,
        json=_entrada(),
    )
    assert calculo.status_code == 200, calculo.text
    body = calculo.json()
    assert "id" not in body
    _assert_tasas(body)

    historico = await cliente_async.get(
        f"/api/v1/empresas/{empresa_id}/indicadores",
        headers=headers,
    )
    assert historico.status_code == 200
    assert historico.json() == []


async def test_should_guardar_y_listar_en_orden_cronologico(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    token = await obtener_token(cliente_async, usuarios_semilla)
    headers = bearer(token)
    empresa_id = await _crear_empresa(cliente_async, headers, "901247000-2")
    ruta = f"/api/v1/empresas/{empresa_id}/indicadores"

    marzo = await cliente_async.post(ruta, headers=headers, json=_entrada(anio=2026, mes=3))
    assert marzo.status_code == 201, marzo.text
    enero = await cliente_async.post(ruta, headers=headers, json=_entrada(anio=2026, mes=1))
    assert enero.status_code == 201, enero.text
    _assert_tasas(enero.json())
    assert enero.json()["empresa_id"] == empresa_id
    assert enero.json()["anio"] == 2026
    assert enero.json()["mes"] == 1
    assert enero.json()["numero_accidentes"] == 2

    duplicado = await cliente_async.post(ruta, headers=headers, json=_entrada(anio=2026, mes=1))
    assert duplicado.status_code == 409
    _assert_error(duplicado.json(), "PERIODO_INDICADOR_DUPLICADO")

    historico = await cliente_async.get(ruta, headers=headers)
    assert historico.status_code == 200
    meses = [item["mes"] for item in historico.json()]
    assert meses == [1, 3]


async def test_should_rechazar_consulta_en_escritura_y_permitir_lectura(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    admin = bearer(await obtener_token(cliente_async, usuarios_semilla))
    consulta = bearer(
        await obtener_token(
            cliente_async, usuarios_semilla, correo=usuarios_semilla.correo_consulta
        )
    )
    empresa_id = await _crear_empresa(cliente_async, admin, "901247000-3")
    ruta = f"/api/v1/empresas/{empresa_id}/indicadores"

    calculo = await cliente_async.post(f"{ruta}/calcular", headers=consulta, json=_entrada())
    assert calculo.status_code == 403
    _assert_error(calculo.json(), "ACCESO_DENEGADO")

    guardado = await cliente_async.post(ruta, headers=admin, json=_entrada(anio=2026, mes=2))
    assert guardado.status_code == 201

    escritura = await cliente_async.post(ruta, headers=consulta, json=_entrada(anio=2026, mes=4))
    assert escritura.status_code == 403

    lectura = await cliente_async.get(ruta, headers=consulta)
    assert lectura.status_code == 200
    assert len(lectura.json()) == 1


async def test_should_responder_404_401_y_422(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    token = await obtener_token(cliente_async, usuarios_semilla)
    headers = bearer(token)
    inexistente = f"/api/v1/empresas/{uuid4()}/indicadores"

    sin_token = await cliente_async.get(inexistente)
    assert sin_token.status_code == 401

    no_existe = await cliente_async.post(
        f"{inexistente}/calcular", headers=headers, json=_entrada()
    )
    assert no_existe.status_code == 404
    _assert_error(no_existe.json(), "EMPRESA_NO_ENCONTRADA")

    empresa_id = await _crear_empresa(cliente_async, headers, "901247000-4")
    ruta = f"/api/v1/empresas/{empresa_id}/indicadores/calcular"

    horas = await cliente_async.post(ruta, headers=headers, json=_entrada(horas_trabajadas="0"))
    assert horas.status_code == 422
    _assert_error(horas.json(), "ERROR_VALIDACION")

    periodos = await cliente_async.post(
        ruta,
        headers=headers,
        json=_entrada(periodos_transcurridos=13, periodos_totales=12),
    )
    assert periodos.status_code == 422
    _assert_error(periodos.json(), "VALOR_ESTADISTICO_INVALIDO")
