"""Puerto de persistencia de consultas normativas."""

from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.models.consulta_normativa import ConsultaNormativa


class RepositorioConsultaNormativa(ABC):
    """Persiste pregunta, respuesta, usuario y empresa."""

    @abstractmethod
    async def guardar(self, consulta: ConsultaNormativa) -> ConsultaNormativa:
        """Inserta la conversación."""

    @abstractmethod
    async def listar_por_empresa(self, empresa_id: UUID) -> list[ConsultaNormativa]:
        """Lista consultas de una empresa (útil en pruebas)."""
