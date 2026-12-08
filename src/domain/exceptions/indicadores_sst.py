"""Excepciones de dominio para períodos de indicadores SST."""

from src.domain.exceptions.base import DomainException


class PeriodoIndicadorDuplicadoError(DomainException):
    """Ya existe un período de indicadores para esa empresa, año y mes."""

    code = "PERIODO_INDICADOR_DUPLICADO"
    http_status = 409

    def __init__(
        self,
        message: str = "Ya existe un período de indicadores para esa empresa",
    ) -> None:
        super().__init__(message)
