"""Adaptador HTTP compatible con chat completions. No registra la clave."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from src.domain.exceptions.asistencia_riesgo import (
    ProveedorModeloNoConfiguradoError,
    ProveedorModeloNoDisponibleError,
)
from src.domain.ports.proveedor_modelo import ProveedorModelo
from src.infrastructure.config.settings import Settings

logger = logging.getLogger(__name__)

TIMEOUT_MODELO_SEGUNDOS = 20.0


class ProveedorModeloHttp(ProveedorModelo):
    """Llama al proveedor solo en el servidor, detrás de la sesión."""

    def __init__(
        self,
        settings: Settings,
        cliente: httpx.AsyncClient | None = None,
    ) -> None:
        self._settings = settings
        self._cliente = cliente

    async def completar(self, instruccion: str, contexto: str) -> str:
        if not self._settings.modelo_configurado:
            raise ProveedorModeloNoConfiguradoError()

        url = _url_completions(self._settings.modelo_base_url or "")
        cuerpo = {
            "model": self._settings.modelo_nombre,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": instruccion},
                {"role": "user", "content": contexto},
            ],
        }
        headers = {
            "Authorization": f"Bearer {self._settings.modelo_api_key}",
            "Content-Type": "application/json",
        }
        try:
            if self._cliente is not None:
                respuesta = await self._cliente.post(url, json=cuerpo, headers=headers)
            else:
                async with httpx.AsyncClient(timeout=TIMEOUT_MODELO_SEGUNDOS) as cliente:
                    respuesta = await cliente.post(url, json=cuerpo, headers=headers)
        except httpx.HTTPError as exc:
            logger.warning("Fallo de red al llamar al proveedor del modelo")
            raise ProveedorModeloNoDisponibleError() from exc

        if respuesta.status_code >= 400:
            logger.warning(
                "El proveedor del modelo respondió estado=%s",
                respuesta.status_code,
            )
            raise ProveedorModeloNoDisponibleError()

        try:
            dato: dict[str, Any] = respuesta.json()
            contenido = dato["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProveedorModeloNoDisponibleError(
                "La respuesta del proveedor del modelo no tiene el formato esperado"
            ) from exc
        if not isinstance(contenido, str) or not contenido.strip():
            raise ProveedorModeloNoDisponibleError(
                "La respuesta del proveedor del modelo no tiene el formato esperado"
            )
        return contenido


class ProveedorModeloNoConfigurado(ProveedorModelo):
    """Corta con 503 sin llamar a la red cuando faltan variables."""

    async def completar(self, instruccion: str, contexto: str) -> str:
        raise ProveedorModeloNoConfiguradoError()


def _url_completions(base_url: str) -> str:
    base = base_url.rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    return f"{base}/chat/completions"
