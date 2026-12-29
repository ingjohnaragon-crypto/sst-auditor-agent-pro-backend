"""Puerto de persistencia de solicitudes de sugerencia."""

from abc import ABC, abstractmethod

from src.domain.models.solicitud_sugerencia import SolicitudSugerencia


class RepositorioSolicitudSugerencia(ABC):
    """Auditoría de quién pidió una sugerencia; no guarda prompt ni clave."""

    @abstractmethod
    async def guardar(self, solicitud: SolicitudSugerencia) -> SolicitudSugerencia:
        """Persiste la solicitud de auditoría."""
