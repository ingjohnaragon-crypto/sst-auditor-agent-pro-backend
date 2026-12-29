"""Adaptador HTTP del modelo: sin red real y sin filtrar la clave."""

import logging

import httpx
import pytest
from src.domain.exceptions.asistencia_riesgo import (
    ProveedorModeloNoConfiguradoError,
    ProveedorModeloNoDisponibleError,
)
from src.infrastructure.config.settings import Settings
from src.infrastructure.modelo.proveedor_modelo_http import (
    ProveedorModeloHttp,
    ProveedorModeloNoConfigurado,
)


def _settings_modelo() -> Settings:
    return Settings(
        _env_file=None,
        modelo_api_key="clave-secreta-de-prueba",
        modelo_base_url="https://modelo.example/v1",
        modelo_nombre="modelo-prueba",
    )


async def test_should_completar_con_respuesta_del_proveedor() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert "clave-secreta-de-prueba" in request.headers["Authorization"]
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": '{"ok": true}'}}]},
        )

    cliente = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    proveedor = ProveedorModeloHttp(_settings_modelo(), cliente=cliente)
    texto = await proveedor.completar("instruccion", "contexto")
    await cliente.aclose()
    assert texto == '{"ok": true}'


async def test_should_503_si_proveedor_responde_error() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "fallo"})

    cliente = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    proveedor = ProveedorModeloHttp(_settings_modelo(), cliente=cliente)
    with pytest.raises(ProveedorModeloNoDisponibleError):
        await proveedor.completar("instruccion", "contexto")
    await cliente.aclose()


async def test_should_503_si_faltan_variables() -> None:
    settings = Settings(_env_file=None)
    proveedor = ProveedorModeloHttp(settings)
    with pytest.raises(ProveedorModeloNoConfiguradoError):
        await proveedor.completar("i", "c")


async def test_should_503_en_doble_no_configurado() -> None:
    with pytest.raises(ProveedorModeloNoConfiguradoError):
        await ProveedorModeloNoConfigurado().completar("i", "c")


async def test_should_no_registrar_clave_en_logs(caplog: pytest.LogCaptureFixture) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": "caido"})

    cliente = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    proveedor = ProveedorModeloHttp(_settings_modelo(), cliente=cliente)
    with caplog.at_level(logging.WARNING), pytest.raises(ProveedorModeloNoDisponibleError):
        await proveedor.completar("instruccion", "contexto")
    await cliente.aclose()
    assert "clave-secreta-de-prueba" not in caplog.text
    assert "Bearer" not in caplog.text
