"""Excepciones de dominio para la generación de reportes PDF."""

from src.domain.exceptions.base import DomainException


class AutoevaluacionNoFinalizadaError(DomainException):
    code = "AUTOEVALUACION_NO_FINALIZADA"
    http_status = 409

    def __init__(
        self,
        message: str = "La autoevaluación debe estar finalizada para generar el reporte",
    ) -> None:
        super().__init__(message)
