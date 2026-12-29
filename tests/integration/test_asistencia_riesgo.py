"""Integración HTTP de sugerencias y consulta normativa."""

from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from src.infrastructure.database.modelos.consulta_normativa_orm import ConsultaNormativaORM
from src.infrastructure.database.modelos.control_riesgo_orm import ControlRiesgoORM
from src.infrastructure.database.modelos.evaluacion_riesgo_orm import EvaluacionRiesgoORM
from src.infrastructure.database.modelos.solicitud_sugerencia_orm import SolicitudSugerenciaORM
from src.infrastructure.modelo.proveedor_modelo_memoria import ProveedorModeloMemoria
from src.main import app
from src.presentation.dependencies.asistencia_riesgo import obtener_proveedor_modelo

from tests.integration.conftest import UsuariosSemilla
from tests.integration.helpers_auth import bearer, obtener_token


@pytest.fixture
def proveedor_memoria() -> ProveedorModeloMemoria:
    doble = ProveedorModeloMemoria()
    app.dependency_overrides[obtener_proveedor_modelo] = lambda: doble
    yield doble
    app.dependency_overrides.pop(obtener_proveedor_modelo, None)


async def _crear_matriz(
    cliente: AsyncClient,
    headers: dict[str, str],
    *,
    nit: str,
) -> tuple[str, str, str]:
    empresa = await cliente.post(
        "/api/v1/empresas",
        headers=headers,
        json={
            "razon_social": "Empresa Asistencia SA",
            "nit": nit,
            "actividad_economica": "Manufactura",
            "nivel_riesgo_arl": "III",
            "numero_trabajadores": 20,
        },
    )
    assert empresa.status_code == 201, empresa.text
    empresa_id = str(empresa.json()["id"])
    proceso = await cliente.post(
        f"/api/v1/empresas/{empresa_id}/procesos-actividades",
        headers=headers,
        json={"nombre": "Soldadura", "es_rutinaria": True},
    )
    peligro = await cliente.post(
        f"/api/v1/procesos-actividades/{proceso.json()['id']}/peligros",
        headers=headers,
        json={
            "clasificacion": "FISICO",
            "descripcion": "Ruido continuo",
            "efectos_posibles": "Hipoacusia",
        },
    )
    return empresa_id, str(peligro.json()["id"]), proceso.json()["id"]


async def test_should_sugerir_valoracion_sin_cambiar_evaluacion(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
    proveedor_memoria: ProveedorModeloMemoria,
) -> None:
    token = await obtener_token(cliente_async, usuarios_semilla)
    headers = bearer(token)
    _empresa_id, peligro_id, _proceso = await _crear_matriz(
        cliente_async, headers, nit="900444555-6"
    )
    creado = await cliente_async.put(
        f"/api/v1/peligros/{peligro_id}/evaluacion",
        headers=headers,
        json={"nivel_deficiencia": 10, "nivel_exposicion": 4, "nivel_consecuencia": 100},
    )
    assert creado.status_code == 201
    antes = await cliente_async.get(f"/api/v1/peligros/{peligro_id}/evaluacion", headers=headers)

    sugerencia = await cliente_async.post(
        f"/api/v1/peligros/{peligro_id}/sugerencias/valoracion",
        headers=headers,
    )
    assert sugerencia.status_code == 200, sugerencia.text
    cuerpo = sugerencia.json()
    assert cuerpo["nivel_deficiencia"] == 6
    assert cuerpo["requiere_confirmacion"] is True
    assert "nivel_probabilidad" not in cuerpo
    assert "nivel_riesgo" not in cuerpo

    despues = await cliente_async.get(f"/api/v1/peligros/{peligro_id}/evaluacion", headers=headers)
    assert despues.json()["nivel_deficiencia"] == antes.json()["nivel_deficiencia"]
    assert despues.json()["nivel_riesgo"] == antes.json()["nivel_riesgo"]

    fabrica = cliente_async.fabrica_sesion  # type: ignore[attr-defined]
    async with fabrica() as sesion:
        total = await sesion.scalar(select(func.count()).select_from(SolicitudSugerenciaORM))
        assert total == 1


async def test_should_401_sin_bearer(
    cliente_async: AsyncClient,
    proveedor_memoria: ProveedorModeloMemoria,
) -> None:
    respuesta = await cliente_async.post(f"/api/v1/peligros/{uuid4()}/sugerencias/valoracion")
    assert respuesta.status_code == 401
    assert respuesta.json()["codigo"] == "TOKEN_INVALIDO"


async def test_should_403_consulta_en_sugerencia(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
    proveedor_memoria: ProveedorModeloMemoria,
) -> None:
    token_admin = await obtener_token(cliente_async, usuarios_semilla)
    _empresa, peligro_id, _p = await _crear_matriz(
        cliente_async, bearer(token_admin), nit="900444555-7"
    )
    token_consulta = await obtener_token(
        cliente_async, usuarios_semilla, correo=usuarios_semilla.correo_consulta
    )
    respuesta = await cliente_async.post(
        f"/api/v1/peligros/{peligro_id}/sugerencias/valoracion",
        headers=bearer(token_consulta),
    )
    assert respuesta.status_code == 403
    assert respuesta.json()["codigo"] == "ACCESO_DENEGADO"


async def test_should_404_peligro_inexistente(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
    proveedor_memoria: ProveedorModeloMemoria,
) -> None:
    token = await obtener_token(cliente_async, usuarios_semilla)
    respuesta = await cliente_async.post(
        f"/api/v1/peligros/{uuid4()}/sugerencias/valoracion",
        headers=bearer(token),
    )
    assert respuesta.status_code == 404
    assert respuesta.json()["codigo"] == "PELIGRO_NO_ENCONTRADO"


async def test_should_422_si_modelo_devuelve_nd_invalido(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
    proveedor_memoria: ProveedorModeloMemoria,
) -> None:
    proveedor_memoria.respuesta = (
        '{"nivel_deficiencia": 7, "nivel_exposicion": 3, '
        '"nivel_consecuencia": 25, "justificacion": "fuera"}'
    )
    token = await obtener_token(cliente_async, usuarios_semilla)
    headers = bearer(token)
    _e, peligro_id, _p = await _crear_matriz(cliente_async, headers, nit="900444555-8")
    respuesta = await cliente_async.post(
        f"/api/v1/peligros/{peligro_id}/sugerencias/valoracion",
        headers=headers,
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "SUGERENCIA_INVALIDA"


async def test_should_503_sin_variables_del_modelo(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    token = await obtener_token(cliente_async, usuarios_semilla)
    headers = bearer(token)
    _e, peligro_id, _p = await _crear_matriz(cliente_async, headers, nit="900444555-9")
    respuesta = await cliente_async.post(
        f"/api/v1/peligros/{peligro_id}/sugerencias/valoracion",
        headers=headers,
    )
    assert respuesta.status_code == 503
    assert respuesta.json()["codigo"] == "PROVEEDOR_MODELO_NO_DISPONIBLE"
    assert "MODELO_API_KEY" not in respuesta.text


async def test_should_sugerir_controles_sin_insertar_filas(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
    proveedor_memoria: ProveedorModeloMemoria,
) -> None:
    token = await obtener_token(cliente_async, usuarios_semilla)
    headers = bearer(token)
    _e, peligro_id, _p = await _crear_matriz(cliente_async, headers, nit="900444556-0")
    evaluacion = await cliente_async.put(
        f"/api/v1/peligros/{peligro_id}/evaluacion",
        headers=headers,
        json={"nivel_deficiencia": 6, "nivel_exposicion": 3, "nivel_consecuencia": 25},
    )
    evaluacion_id = evaluacion.json()["id"]
    respuesta = await cliente_async.post(
        f"/api/v1/evaluaciones-riesgo/{evaluacion_id}/sugerencias/controles",
        headers=headers,
    )
    assert respuesta.status_code == 200, respuesta.text
    cuerpo = respuesta.json()
    assert cuerpo["requiere_confirmacion"] is True
    assert cuerpo["cita"]["norma"] == "Decreto 1072 de 2015"

    lista = await cliente_async.get(
        f"/api/v1/evaluaciones-riesgo/{evaluacion_id}/controles",
        headers=headers,
    )
    assert lista.json() == []
    fabrica = cliente_async.fabrica_sesion  # type: ignore[attr-defined]
    async with fabrica() as sesion:
        total = await sesion.scalar(select(func.count()).select_from(ControlRiesgoORM))
        assert total == 0


async def test_should_consulta_persistir_sin_alterar_matriz(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
    proveedor_memoria: ProveedorModeloMemoria,
) -> None:
    token_admin = await obtener_token(cliente_async, usuarios_semilla)
    headers_admin = bearer(token_admin)
    empresa_id, peligro_id, _p = await _crear_matriz(
        cliente_async, headers_admin, nit="900444556-1"
    )
    await cliente_async.put(
        f"/api/v1/peligros/{peligro_id}/evaluacion",
        headers=headers_admin,
        json={"nivel_deficiencia": 2, "nivel_exposicion": 2, "nivel_consecuencia": 10},
    )
    token_consulta = await obtener_token(
        cliente_async, usuarios_semilla, correo=usuarios_semilla.correo_consulta
    )
    respuesta = await cliente_async.post(
        f"/api/v1/empresas/{empresa_id}/consultas-normativas",
        headers=bearer(token_consulta),
        json={"pregunta": "¿Qué pide el Decreto 1072 sobre peligros?"},
    )
    assert respuesta.status_code == 200, respuesta.text
    cuerpo = respuesta.json()
    assert "aviso" in cuerpo
    assert "no reemplaza" in cuerpo["aviso"]

    matriz = await cliente_async.get(
        f"/api/v1/empresas/{empresa_id}/matriz-riesgos",
        headers=headers_admin,
    )
    assert matriz.json()["procesos"][0]["peligros"][0]["evaluacion"]["nivel_deficiencia"] == 2

    fabrica = cliente_async.fabrica_sesion  # type: ignore[attr-defined]
    async with fabrica() as sesion:
        filas = (await sesion.execute(select(ConsultaNormativaORM))).scalars().all()
        assert len(filas) == 1
        assert str(filas[0].empresa_id) == empresa_id
        evals = await sesion.scalar(select(func.count()).select_from(EvaluacionRiesgoORM))
        assert evals == 1


async def test_should_404_consulta_empresa_inexistente(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
    proveedor_memoria: ProveedorModeloMemoria,
) -> None:
    token = await obtener_token(cliente_async, usuarios_semilla)
    respuesta = await cliente_async.post(
        f"/api/v1/empresas/{uuid4()}/consultas-normativas",
        headers=bearer(token),
        json={"pregunta": "hola"},
    )
    assert respuesta.status_code == 404
    assert respuesta.json()["codigo"] == "EMPRESA_NO_ENCONTRADA"
