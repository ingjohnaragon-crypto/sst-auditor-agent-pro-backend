"""Router de administración de usuarios, perfiles y catálogo de permisos."""

from uuid import UUID

from fastapi import APIRouter, Depends, Response
from fastapi import status as http_status

from src.application.dto.accesos import (
    RespuestaFuncionalidadAcceso,
    RespuestaPerfilAcceso,
    RespuestaUsuarioAcceso,
    SolicitudActualizarPerfilAcceso,
    SolicitudActualizarUsuarioAcceso,
    SolicitudCrearPerfilAcceso,
    SolicitudCrearUsuarioAcceso,
    SolicitudReemplazarPerfilesUsuario,
    SolicitudReemplazarPermisosPerfil,
)
from src.application.dto.respuesta_error import RespuestaError
from src.application.services.servicio_gestion_usuarios import ServicioGestionUsuarios
from src.application.services.servicio_perfiles import ServicioPerfiles
from src.domain.exceptions.autenticacion import TokenInvalidoException
from src.domain.models.codigos_permiso import ACCESOS_ADMINISTRAR
from src.domain.models.usuario import Usuario
from src.presentation.dependencies.accesos import (
    obtener_servicio_gestion_usuarios,
    obtener_servicio_perfiles,
)
from src.presentation.dependencies.autenticacion import requerir_permiso

RESPUESTAS_ACCESOS: dict[int | str, dict[str, object]] = {
    401: {
        "model": RespuestaError,
        "description": "Token inválido o ausente (TOKEN_INVALIDO)",
    },
    403: {
        "model": RespuestaError,
        "description": "Permiso insuficiente (ACCESO_DENEGADO)",
    },
    422: {"model": RespuestaError, "description": "Datos de entrada inválidos"},
}

router = APIRouter(prefix="/accesos", tags=["Accesos"])


def _id_actor(usuario: Usuario) -> UUID:
    if usuario.id is None:
        raise TokenInvalidoException()
    return usuario.id


@router.get(
    "/funcionalidades",
    response_model=list[RespuestaFuncionalidadAcceso],
    responses=RESPUESTAS_ACCESOS,
    summary="Lista funcionalidades y sus permisos",
)
async def listar_funcionalidades(
    _actor: Usuario = Depends(requerir_permiso(ACCESOS_ADMINISTRAR)),
    servicio: ServicioPerfiles = Depends(obtener_servicio_perfiles),
) -> list[RespuestaFuncionalidadAcceso]:
    return await servicio.listar_funcionalidades()


@router.get(
    "/usuarios",
    response_model=list[RespuestaUsuarioAcceso],
    responses=RESPUESTAS_ACCESOS,
    summary="Lista usuarios ordenados por nombre",
)
async def listar_usuarios(
    _actor: Usuario = Depends(requerir_permiso(ACCESOS_ADMINISTRAR)),
    servicio: ServicioGestionUsuarios = Depends(obtener_servicio_gestion_usuarios),
) -> list[RespuestaUsuarioAcceso]:
    return await servicio.listar()


@router.post(
    "/usuarios",
    status_code=http_status.HTTP_201_CREATED,
    response_model=RespuestaUsuarioAcceso,
    responses={
        **RESPUESTAS_ACCESOS,
        404: {"model": RespuestaError, "description": "Perfil inexistente (PERFIL_NO_ENCONTRADO)"},
        409: {"model": RespuestaError, "description": "Correo duplicado (CORREO_DUPLICADO)"},
    },
    summary="Crea un usuario con perfiles y contraseña inicial",
)
async def crear_usuario(
    solicitud: SolicitudCrearUsuarioAcceso,
    actor: Usuario = Depends(requerir_permiso(ACCESOS_ADMINISTRAR)),
    servicio: ServicioGestionUsuarios = Depends(obtener_servicio_gestion_usuarios),
) -> RespuestaUsuarioAcceso:
    return await servicio.crear(solicitud, _id_actor(actor))


@router.patch(
    "/usuarios/{id}",
    response_model=RespuestaUsuarioAcceso,
    responses={
        **RESPUESTAS_ACCESOS,
        404: {
            "model": RespuestaError,
            "description": "Usuario inexistente (USUARIO_NO_ENCONTRADO)",
        },
        409: {
            "model": RespuestaError,
            "description": "CORREO_DUPLICADO o ULTIMO_SUPERADMIN",
        },
    },
    summary="Actualiza datos, estado o contraseña de un usuario",
)
async def actualizar_usuario(
    id: UUID,
    solicitud: SolicitudActualizarUsuarioAcceso,
    actor: Usuario = Depends(requerir_permiso(ACCESOS_ADMINISTRAR)),
    servicio: ServicioGestionUsuarios = Depends(obtener_servicio_gestion_usuarios),
) -> RespuestaUsuarioAcceso:
    return await servicio.actualizar(id, solicitud, _id_actor(actor))


@router.put(
    "/usuarios/{id}/perfiles",
    response_model=RespuestaUsuarioAcceso,
    responses={
        **RESPUESTAS_ACCESOS,
        404: {
            "model": RespuestaError,
            "description": "USUARIO_NO_ENCONTRADO o PERFIL_NO_ENCONTRADO",
        },
        409: {"model": RespuestaError, "description": "ULTIMO_SUPERADMIN"},
    },
    summary="Reemplaza los perfiles de un usuario",
)
async def reemplazar_perfiles_usuario(
    id: UUID,
    solicitud: SolicitudReemplazarPerfilesUsuario,
    actor: Usuario = Depends(requerir_permiso(ACCESOS_ADMINISTRAR)),
    servicio: ServicioGestionUsuarios = Depends(obtener_servicio_gestion_usuarios),
) -> RespuestaUsuarioAcceso:
    return await servicio.reemplazar_perfiles(id, solicitud, _id_actor(actor))


@router.get(
    "/perfiles",
    response_model=list[RespuestaPerfilAcceso],
    responses=RESPUESTAS_ACCESOS,
    summary="Lista perfiles ordenados por nombre",
)
async def listar_perfiles(
    _actor: Usuario = Depends(requerir_permiso(ACCESOS_ADMINISTRAR)),
    servicio: ServicioPerfiles = Depends(obtener_servicio_perfiles),
) -> list[RespuestaPerfilAcceso]:
    return await servicio.listar()


@router.post(
    "/perfiles",
    status_code=http_status.HTTP_201_CREATED,
    response_model=RespuestaPerfilAcceso,
    responses={
        **RESPUESTAS_ACCESOS,
        409: {"model": RespuestaError, "description": "Perfil duplicado (PERFIL_DUPLICADO)"},
    },
    summary="Crea un perfil y deriva su código del nombre",
)
async def crear_perfil(
    solicitud: SolicitudCrearPerfilAcceso,
    actor: Usuario = Depends(requerir_permiso(ACCESOS_ADMINISTRAR)),
    servicio: ServicioPerfiles = Depends(obtener_servicio_perfiles),
) -> RespuestaPerfilAcceso:
    return await servicio.crear(solicitud, _id_actor(actor))


@router.patch(
    "/perfiles/{id}",
    response_model=RespuestaPerfilAcceso,
    responses={
        **RESPUESTAS_ACCESOS,
        404: {"model": RespuestaError, "description": "Perfil inexistente (PERFIL_NO_ENCONTRADO)"},
        409: {
            "model": RespuestaError,
            "description": "PERFIL_DUPLICADO o PERFIL_DE_SISTEMA",
        },
    },
    summary="Renombra un perfil sin cambiar su código",
)
async def actualizar_perfil(
    id: UUID,
    solicitud: SolicitudActualizarPerfilAcceso,
    actor: Usuario = Depends(requerir_permiso(ACCESOS_ADMINISTRAR)),
    servicio: ServicioPerfiles = Depends(obtener_servicio_perfiles),
) -> RespuestaPerfilAcceso:
    return await servicio.actualizar(id, solicitud, _id_actor(actor))


@router.put(
    "/perfiles/{id}/permisos",
    response_model=RespuestaPerfilAcceso,
    responses={
        **RESPUESTAS_ACCESOS,
        404: {"model": RespuestaError, "description": "Perfil inexistente (PERFIL_NO_ENCONTRADO)"},
        409: {"model": RespuestaError, "description": "PERFIL_DE_SISTEMA"},
    },
    summary="Reemplaza los permisos de un perfil",
)
async def reemplazar_permisos_perfil(
    id: UUID,
    solicitud: SolicitudReemplazarPermisosPerfil,
    actor: Usuario = Depends(requerir_permiso(ACCESOS_ADMINISTRAR)),
    servicio: ServicioPerfiles = Depends(obtener_servicio_perfiles),
) -> RespuestaPerfilAcceso:
    return await servicio.reemplazar_permisos(id, solicitud, _id_actor(actor))


@router.delete(
    "/perfiles/{id}",
    status_code=http_status.HTTP_204_NO_CONTENT,
    responses={
        **RESPUESTAS_ACCESOS,
        404: {"model": RespuestaError, "description": "Perfil inexistente (PERFIL_NO_ENCONTRADO)"},
        409: {
            "model": RespuestaError,
            "description": "PERFIL_EN_USO o PERFIL_DE_SISTEMA",
        },
    },
    summary="Borra un perfil que no esté en uso",
)
async def borrar_perfil(
    id: UUID,
    actor: Usuario = Depends(requerir_permiso(ACCESOS_ADMINISTRAR)),
    servicio: ServicioPerfiles = Depends(obtener_servicio_perfiles),
) -> Response:
    await servicio.borrar(id, _id_actor(actor))
    return Response(status_code=http_status.HTTP_204_NO_CONTENT)
