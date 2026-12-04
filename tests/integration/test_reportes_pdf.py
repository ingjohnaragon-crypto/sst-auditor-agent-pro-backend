"""Integración HTTP de los reportes PDF SP-246."""

from decimal import Decimal
from uuid import uuid4

from httpx import AsyncClient

from tests.integration.conftest import CatalogoSemilla, UsuariosSemilla
from tests.integration.helpers_auth import bearer, obtener_token


async def _crear_empresa_y_auto_finalizada(
    cliente: AsyncClient,
    headers: dict[str, str],
    catalogo: CatalogoSemilla,
    *,
    nit: str,
) -> tuple[str, str]:
    empresa = await cliente.post(
        "/api/v1/empresas",
        headers=headers,
        json={
            "razon_social": "Empresa Reportes SA",
            "nit": nit,
            "actividad_economica": "Consultoría SST",
            "nivel_riesgo_arl": "III",
            "numero_trabajadores": 25,
        },
    )
    assert empresa.status_code == 201
    empresa_id = empresa.json()["id"]

    auto = await cliente.post(
        "/api/v1/autoevaluaciones",
        headers=headers,
        json={"empresa_id": empresa_id, "fecha": "2026-07-01"},
    )
    assert auto.status_code == 201
    auto_id = auto.json()["id"]

    for estandar_id in catalogo.estandar_ids:
        cal = await cliente.put(
            f"/api/v1/autoevaluaciones/{auto_id}/calificaciones/{estandar_id}",
            headers=headers,
            json={"resultado": "CUMPLE"},
        )
        assert cal.status_code == 200

    fin = await cliente.post(
        f"/api/v1/autoevaluaciones/{auto_id}/finalizar",
        headers=headers,
    )
    assert fin.status_code == 200
    assert Decimal(str(fin.json()["puntaje_total"])) > 0
    return empresa_id, auto_id


async def test_evaluacion_inicial_pdf_finalizada(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
    catalogo_semilla: CatalogoSemilla,
) -> None:
    token = await obtener_token(cliente_async, usuarios_semilla)
    headers = bearer(token)
    _empresa_id, auto_id = await _crear_empresa_y_auto_finalizada(
        cliente_async, headers, catalogo_semilla, nit="900246001-1"
    )

    resp = await cliente_async.get(
        f"/api/v1/autoevaluaciones/{auto_id}/reporte-evaluacion-inicial",
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/pdf")
    assert "attachment; filename=" in resp.headers["content-disposition"]
    assert "evaluacion-inicial-" in resp.headers["content-disposition"]
    assert resp.content.startswith(b"%PDF")


async def test_evaluacion_inicial_borrador_409(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    token = await obtener_token(cliente_async, usuarios_semilla)
    headers = bearer(token)
    empresa = await cliente_async.post(
        "/api/v1/empresas",
        headers=headers,
        json={
            "razon_social": "Borrador PDF SA",
            "nit": "900246002-2",
            "actividad_economica": "Consultoría",
            "nivel_riesgo_arl": "II",
            "numero_trabajadores": 5,
        },
    )
    empresa_id = empresa.json()["id"]
    auto = await cliente_async.post(
        "/api/v1/autoevaluaciones",
        headers=headers,
        json={"empresa_id": empresa_id, "fecha": "2026-07-02"},
    )
    auto_id = auto.json()["id"]

    resp = await cliente_async.get(
        f"/api/v1/autoevaluaciones/{auto_id}/reporte-evaluacion-inicial",
        headers=headers,
    )
    assert resp.status_code == 409
    assert resp.json()["codigo"] == "AUTOEVALUACION_NO_FINALIZADA"


async def test_reporte_ejecutivo_y_acta_sin_peligros(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
    catalogo_semilla: CatalogoSemilla,
) -> None:
    token = await obtener_token(cliente_async, usuarios_semilla)
    headers = bearer(token)
    empresa_id, _auto_id = await _crear_empresa_y_auto_finalizada(
        cliente_async, headers, catalogo_semilla, nit="900246003-3"
    )

    ejecutivo = await cliente_async.get(
        f"/api/v1/empresas/{empresa_id}/reporte-ejecutivo",
        headers=headers,
    )
    assert ejecutivo.status_code == 200
    assert ejecutivo.content.startswith(b"%PDF")
    assert "reporte-ejecutivo-" in ejecutivo.headers["content-disposition"]

    acta = await cliente_async.get(
        f"/api/v1/empresas/{empresa_id}/acta-copasst",
        headers=headers,
    )
    assert acta.status_code == 200
    assert acta.content.startswith(b"%PDF")
    assert "acta-copasst-" in acta.headers["content-disposition"]


async def test_consulta_puede_descargar_reportes(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
    catalogo_semilla: CatalogoSemilla,
) -> None:
    token_admin = await obtener_token(cliente_async, usuarios_semilla)
    headers_admin = bearer(token_admin)
    empresa_id, auto_id = await _crear_empresa_y_auto_finalizada(
        cliente_async, headers_admin, catalogo_semilla, nit="900246004-4"
    )

    token_consulta = await obtener_token(
        cliente_async,
        usuarios_semilla,
        correo=usuarios_semilla.correo_consulta,
    )
    headers = bearer(token_consulta)

    evaluacion = await cliente_async.get(
        f"/api/v1/autoevaluaciones/{auto_id}/reporte-evaluacion-inicial",
        headers=headers,
    )
    assert evaluacion.status_code == 200
    assert evaluacion.content.startswith(b"%PDF")

    ejecutivo = await cliente_async.get(
        f"/api/v1/empresas/{empresa_id}/reporte-ejecutivo",
        headers=headers,
    )
    assert ejecutivo.status_code == 200
    assert ejecutivo.content.startswith(b"%PDF")

    acta = await cliente_async.get(
        f"/api/v1/empresas/{empresa_id}/acta-copasst",
        headers=headers,
    )
    assert acta.status_code == 200
    assert acta.content.startswith(b"%PDF")


async def test_reportes_requieren_token(
    cliente_async: AsyncClient,
) -> None:
    empresa_id = str(uuid4())
    auto_id = str(uuid4())
    assert (
        await cliente_async.get(f"/api/v1/autoevaluaciones/{auto_id}/reporte-evaluacion-inicial")
    ).status_code == 401
    assert (
        await cliente_async.get(f"/api/v1/empresas/{empresa_id}/reporte-ejecutivo")
    ).status_code == 401
    assert (
        await cliente_async.get(f"/api/v1/empresas/{empresa_id}/acta-copasst")
    ).status_code == 401


async def test_reportes_404_ids_inexistentes(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    token = await obtener_token(cliente_async, usuarios_semilla)
    headers = bearer(token)
    fantasma = str(uuid4())

    auto = await cliente_async.get(
        f"/api/v1/autoevaluaciones/{fantasma}/reporte-evaluacion-inicial",
        headers=headers,
    )
    assert auto.status_code == 404

    ejecutivo = await cliente_async.get(
        f"/api/v1/empresas/{fantasma}/reporte-ejecutivo",
        headers=headers,
    )
    assert ejecutivo.status_code == 404

    acta = await cliente_async.get(
        f"/api/v1/empresas/{fantasma}/acta-copasst",
        headers=headers,
    )
    assert acta.status_code == 404
