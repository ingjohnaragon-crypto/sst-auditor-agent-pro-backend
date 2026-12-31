"""Excepciones de dominio para parámetros normativos y vigencias."""

from src.domain.exceptions.base import DomainException


class DatosParametroInvalidosError(DomainException):
    """Datos de parámetro o vigencia que no cumplen invariantes (422)."""

    code = "DATOS_PARAMETRO_INVALIDOS"
    http_status = 422

    def __init__(self, message: str = "Los datos del parámetro normativo no son válidos") -> None:
        super().__init__(message)


class ValorParametroInvalidoError(DomainException):
    """El valor JSON de la vigencia no es admisible (422)."""

    code = "VALOR_PARAMETRO_INVALIDO"
    http_status = 422

    def __init__(self, message: str = "El valor del parámetro normativo no es válido") -> None:
        super().__init__(message)


class VigenciaDesdeInvalidaError(DomainException):
    """La fecha de inicio de la nueva vigencia no es posterior a la abierta (422)."""

    code = "VIGENCIA_DESDE_INVALIDA"
    http_status = 422

    def __init__(
        self,
        message: str = "La vigencia nueva debe empezar después de la vigencia abierta",
    ) -> None:
        super().__init__(message)


class ParametroNoEncontradoError(DomainException):
    """El parámetro solicitado no existe (404)."""

    code = "PARAMETRO_NO_ENCONTRADO"
    http_status = 404

    def __init__(self, message: str = "El parámetro normativo no fue encontrado") -> None:
        super().__init__(message)


class VigenciaNoEncontradaError(DomainException):
    """La vigencia solicitada no existe (404)."""

    code = "VIGENCIA_NO_ENCONTRADA"
    http_status = 404

    def __init__(self, message: str = "La vigencia del parámetro no fue encontrada") -> None:
        super().__init__(message)


class VigenciaSolapadaError(DomainException):
    """Hay otra vigencia del mismo código cuyo intervalo se cruza (409)."""

    code = "VIGENCIA_SOLAPADA"
    http_status = 409

    def __init__(
        self,
        message: str = "Ya existe una vigencia que se cruza con el intervalo indicado",
    ) -> None:
        super().__init__(message)


class VigenciaAbiertaDuplicadaError(DomainException):
    """El parámetro ya tiene una vigencia abierta (409)."""

    code = "VIGENCIA_ABIERTA_DUPLICADA"
    http_status = 409

    def __init__(
        self,
        message: str = "El parámetro ya tiene una vigencia abierta",
    ) -> None:
        super().__init__(message)


class VigenciaEnUsoError(DomainException):
    """La vigencia ya fue usada por una evaluación y no admite edición (409)."""

    code = "VIGENCIA_EN_USO"
    http_status = 409

    def __init__(
        self,
        message: str = "La vigencia ya fue usada por una evaluación y no admite edición",
    ) -> None:
        super().__init__(message)
