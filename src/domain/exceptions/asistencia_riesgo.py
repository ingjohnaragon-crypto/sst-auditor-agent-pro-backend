"""Excepciones de dominio de la asistencia para valoración del riesgo."""

from src.domain.exceptions.base import DomainException


class SugerenciaInvalidaError(DomainException):
    code = "SUGERENCIA_INVALIDA"
    http_status = 422

    def __init__(self, message: str = "La sugerencia del modelo no es válida") -> None:
        super().__init__(message)


class ProveedorModeloNoDisponibleError(DomainException):
    code = "PROVEEDOR_MODELO_NO_DISPONIBLE"
    http_status = 503

    def __init__(
        self,
        message: str = "El proveedor del modelo no está disponible",
    ) -> None:
        super().__init__(message)


class ProveedorModeloNoConfiguradoError(ProveedorModeloNoDisponibleError):
    """Faltan variables de entorno del modelo; no se llama al proveedor."""

    def __init__(
        self,
        message: str = "El proveedor del modelo no está configurado",
    ) -> None:
        super().__init__(message)


class PreguntaConsultaInvalidaError(DomainException):
    code = "PREGUNTA_CONSULTA_INVALIDA"
    http_status = 422

    def __init__(self, message: str = "La pregunta de consulta no puede estar vacía") -> None:
        super().__init__(message)
