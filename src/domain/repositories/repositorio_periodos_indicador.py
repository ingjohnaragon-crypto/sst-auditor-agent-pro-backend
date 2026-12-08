"""Puerto de persistencia de períodos de indicadores."""

from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.models.periodo_indicador import PeriodoIndicador


class RepositorioPeriodosIndicador(ABC):
    @abstractmethod
    async def guardar(self, periodo: PeriodoIndicador) -> PeriodoIndicador:
        """Persiste un período nuevo."""

    @abstractmethod
    async def existe(self, empresa_id: UUID, anio: int, mes: int) -> bool:
        """Indica si la empresa ya tiene ese año y mes."""

    @abstractmethod
    async def listar_por_empresa(self, empresa_id: UUID) -> list[PeriodoIndicador]:
        """Lista los períodos en orden cronológico ascendente."""
