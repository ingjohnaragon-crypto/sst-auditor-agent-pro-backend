"""Pruebas de integración de la fábrica `requerir_permiso`."""

from collections.abc import Iterator

import pytest
from fastapi import Depends
from fastapi.routing import APIRoute
from httpx import AsyncClient
from src.domain.models.codigos_permiso import CODIGOS_PERMISO, EMPRESAS_CREAR
from src.domain.models.usuario import Usuario
from src.infrastructure.repositories.repositorio_perfil_sqlalchemy import (
    RepositorioPerfilSQLAlchemy,
)
from src.infrastructure.repositories.repositorio_permiso_sqlalchemy import (
    RepositorioPermisoSQLAlchemy,
)
from src.main import app
from src.presentation.dependencies.autenticacion import requerir_permiso

from tests.integration.conftest import UsuariosSemilla

RUTA_EMPRESAS_CREAR = "/api/v1/_test/empresas-crear"
RUTAS_SIN_PERMISO = {
    ("GET", "/health"),
    ("GET", "/api/v1/ping"),
    ("POST", "/api/v1/auth/login"),
    ("POST", "/api/v1/auth/refresh"),
    ("GET", "/api/v1/auth/yo"),
    ("GET", "/api/v1/empresas"),
    ("GET", "/api/v1/empresas/{id}"),
    ("GET", "/api/v1/descargas/evidencias"),
}


@pytest.fixture(autouse=True)
def ruta_empresas_crear() -> Iterator[None]:
    """Monta y desmonta una ruta auxiliar protegida solo durante estas pruebas."""

    async def endpoint_empresas_crear(
        _usuario: Usuario = Depends(requerir_permiso(EMPRESAS_CREAR)),
    ) -> dict[str, bool]:
        return {"autorizado": True}

    app.add_api_route(
        RUTA_EMPRESAS_CREAR,
        endpoint_empresas_crear,
        methods=["GET"],
        include_in_schema=False,
    )
    yield
    app.router.routes = [
        ruta for ruta in app.router.routes if getattr(ruta, "path", None) != RUTA_EMPRESAS_CREAR
    ]


def _assert_respuesta_error(body: dict[str, object], codigo: str) -> None:
    assert body["exito"] is False
    assert body["codigo"] == codigo
    assert isinstance(body["mensaje"], str)


async def _tokens_de(cliente: AsyncClient, correo: str, contrasena: str) -> dict[str, object]:
    respuesta = await cliente.post(
        "/api/v1/auth/login",
        json={"correo": correo, "contrasena": contrasena},
    )
    assert respuesta.status_code == 200
    return respuesta.json()


def _permisos_declarados(dependant: object) -> list[str]:
    encontrados: list[str] = []
    llamada = getattr(dependant, "call", None)
    codigo = getattr(llamada, "permiso_requerido", None)
    if isinstance(codigo, str):
        encontrados.append(codigo)
    for dependencia in getattr(dependant, "dependencies", []):
        encontrados.extend(_permisos_declarados(dependencia))
    return encontrados


async def test_should_responder_200_when_usuario_tiene_el_permiso(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    tokens = await _tokens_de(
        cliente_async, usuarios_semilla.correo_admin, usuarios_semilla.contrasena
    )

    respuesta = await cliente_async.get(
        RUTA_EMPRESAS_CREAR,
        headers={"Authorization": f"Bearer {tokens['token_acceso']}"},
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == {"autorizado": True}


async def test_should_responder_403_when_usuario_sin_el_permiso(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    tokens = await _tokens_de(
        cliente_async, usuarios_semilla.correo_consulta, usuarios_semilla.contrasena
    )

    respuesta = await cliente_async.get(
        RUTA_EMPRESAS_CREAR,
        headers={"Authorization": f"Bearer {tokens['token_acceso']}"},
    )

    assert respuesta.status_code == 403
    _assert_respuesta_error(respuesta.json(), "ACCESO_DENEGADO")


async def test_should_responder_403_when_permiso_retirado_con_el_mismo_token(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    tokens = await _tokens_de(
        cliente_async, usuarios_semilla.correo_admin, usuarios_semilla.contrasena
    )
    encabezado = {"Authorization": f"Bearer {tokens['token_acceso']}"}
    permitido = await cliente_async.post(
        "/api/v1/empresas",
        headers=encabezado,
        json={
            "razon_social": "Empresa Permiso",
            "nit": "900111222-1",
            "actividad_economica": "Servicios",
            "nivel_riesgo_arl": "I",
            "numero_trabajadores": 10,
        },
    )
    assert permitido.status_code == 201

    fabrica = cliente_async.fabrica_sesion  # type: ignore[attr-defined]
    async with fabrica() as sesion:
        repo_perfil = RepositorioPerfilSQLAlchemy(sesion)
        repo_permiso = RepositorioPermisoSQLAlchemy(sesion)
        perfil = await repo_perfil.buscar_por_codigo("ADMINISTRADOR")
        assert perfil is not None
        catalogo = await repo_permiso.listar()
        perfil.reemplazar_permisos(
            [permiso for permiso in perfil.permisos if permiso.codigo != EMPRESAS_CREAR],
            catalogo,
        )
        await repo_perfil.guardar(perfil)
        await sesion.commit()

    denegado = await cliente_async.post(
        "/api/v1/empresas",
        headers=encabezado,
        json={
            "razon_social": "Empresa Sin Permiso",
            "nit": "900111223-2",
            "actividad_economica": "Servicios",
            "nivel_riesgo_arl": "I",
            "numero_trabajadores": 10,
        },
    )
    assert denegado.status_code == 403
    _assert_respuesta_error(denegado.json(), "ACCESO_DENEGADO")


def test_should_declarar_permiso_del_catalogo_en_toda_ruta_de_negocio() -> None:
    faltantes: list[str] = []
    for ruta in app.routes:
        if not isinstance(ruta, APIRoute):
            continue
        metodos = ruta.methods - {"HEAD"}
        for metodo in metodos:
            if (metodo, ruta.path) in RUTAS_SIN_PERMISO:
                continue
            if ruta.path.startswith("/api/v1/auth/"):
                continue
            permisos = _permisos_declarados(ruta.dependant)
            if not permisos or any(codigo not in CODIGOS_PERMISO for codigo in permisos):
                faltantes.append(f"{metodo} {ruta.path}")
    assert faltantes == []
