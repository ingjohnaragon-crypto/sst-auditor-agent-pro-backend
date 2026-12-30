"""Excepciones de dominio para funcionalidades, permisos, perfiles y usuarios."""

from src.domain.exceptions.base import DomainException


class UsuarioNoEncontradoError(DomainException):
    """El usuario solicitado no existe (404)."""

    code = "USUARIO_NO_ENCONTRADO"
    http_status = 404

    def __init__(self, message: str = "El usuario no fue encontrado") -> None:
        super().__init__(message)


class PerfilNoEncontradoError(DomainException):
    """El perfil solicitado no existe (404)."""

    code = "PERFIL_NO_ENCONTRADO"
    http_status = 404

    def __init__(self, message: str = "El perfil no fue encontrado") -> None:
        super().__init__(message)


class CorreoDuplicadoError(DomainException):
    """Ya existe un usuario con ese correo (409)."""

    code = "CORREO_DUPLICADO"
    http_status = 409

    def __init__(self, message: str = "Ya existe un usuario con ese correo") -> None:
        super().__init__(message)


class PerfilDuplicadoError(DomainException):
    """Ya existe un perfil con ese nombre (409)."""

    code = "PERFIL_DUPLICADO"
    http_status = 409

    def __init__(self, message: str = "Ya existe un perfil con ese nombre") -> None:
        super().__init__(message)


class PerfilEnUsoError(DomainException):
    """El perfil está asignado a algún usuario y no se puede borrar (409)."""

    code = "PERFIL_EN_USO"
    http_status = 409

    def __init__(self, message: str = "El perfil está asignado a algún usuario") -> None:
        super().__init__(message)


class PerfilDeSistemaError(DomainException):
    """Un perfil de sistema no se edita, no cambia permisos y no se borra (409)."""

    code = "PERFIL_DE_SISTEMA"
    http_status = 409

    def __init__(
        self, message: str = "El perfil de sistema no se puede modificar ni borrar"
    ) -> None:
        super().__init__(message)


class UltimoSuperadminError(DomainException):
    """Debe quedar al menos un superadministrador activo (409)."""

    code = "ULTIMO_SUPERADMIN"
    http_status = 409

    def __init__(self, message: str = "Debe quedar al menos un superadministrador activo") -> None:
        super().__init__(message)


class PermisoDesconocidoError(DomainException):
    """El código de permiso no existe en el catálogo (422)."""

    code = "PERMISO_DESCONOCIDO"
    http_status = 422

    def __init__(self, message: str = "El permiso no existe en el catálogo") -> None:
        super().__init__(message)


class PermisoReservadoError(DomainException):
    """Un permiso reservado no se asigna a un perfil común (422)."""

    code = "PERMISO_RESERVADO"
    http_status = 422

    def __init__(
        self, message: str = "El permiso reservado no se puede asignar a este perfil"
    ) -> None:
        super().__init__(message)


class PermisoVerRequeridoError(DomainException):
    """Una acción exige el permiso ver de su funcionalidad (422)."""

    code = "PERMISO_VER_REQUERIDO"
    http_status = 422

    def __init__(
        self,
        message: str = "Para asignar una acción se requiere el permiso ver de su funcionalidad",
    ) -> None:
        super().__init__(message)


class DatosAccesoInvalidosError(DomainException):
    """Datos de funcionalidad, permiso o perfil inválidos (422)."""

    code = "DATOS_ACCESO_INVALIDOS"
    http_status = 422

    def __init__(self, message: str) -> None:
        super().__init__(message)
