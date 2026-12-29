"""Puerto de dominio para completar texto con un modelo externo."""

from abc import ABC, abstractmethod


class ProveedorModelo(ABC):
    """El dominio no importa HTTP ni conoce la clave del proveedor."""

    @abstractmethod
    async def completar(self, instruccion: str, contexto: str) -> str:
        """Devuelve el texto generado a partir de la instrucción y el contexto."""
