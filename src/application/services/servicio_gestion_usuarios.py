"""Casos de uso de alta, edición y asignación de perfiles de usuario."""

import logging
from uuid import UUID

from src.application.dto.accesos import (
    RespuestaUsuarioAcceso,
    SolicitudActualizarUsuarioAcceso,
    SolicitudCrearUsuarioAcceso,
    SolicitudReemplazarPerfilesUsuario,
)
from src.application.mappers.mapper_accesos import MapperAccesos
from src.domain.exceptions.accesos import (
    CorreoDuplicadoError,
    PerfilNoEncontradoError,
    UltimoSuperadminError,
    UsuarioNoEncontradoError,
)
from src.domain.models.perfil import CODIGO_PERFIL_SUPERADMIN, Perfil
from src.domain.models.usuario import Usuario
from src.domain.repositories.repositorio_perfil import RepositorioPerfil
from src.domain.repositories.repositorio_usuario import RepositorioUsuario
from src.domain.repositories.servicio_hash_contrasena import ServicioHashContrasena

logger = logging.getLogger(__name__)


class ServicioGestionUsuarios:
    """Administra usuarios y sus perfiles. No borra filas."""

    def __init__(
        self,
        repositorio_usuario: RepositorioUsuario,
        repositorio_perfil: RepositorioPerfil,
        servicio_hash: ServicioHashContrasena,
    ) -> None:
        self._usuarios = repositorio_usuario
        self._perfiles = repositorio_perfil
        self._hash = servicio_hash

    async def listar(self) -> list[RespuestaUsuarioAcceso]:
        usuarios = await self._usuarios.listar()
        respuestas: list[RespuestaUsuarioAcceso] = []
        for usuario in usuarios:
            respuestas.append(await self._a_respuesta(usuario))
        return respuestas

    async def crear(
        self, solicitud: SolicitudCrearUsuarioAcceso, actor_id: UUID
    ) -> RespuestaUsuarioAcceso:
        if await self._usuarios.existe_por_correo(solicitud.correo):
            raise CorreoDuplicadoError()
        await self._exigir_perfiles(solicitud.perfil_ids)
        usuario = Usuario.crear(
            nombre_completo=solicitud.nombre_completo,
            correo=solicitud.correo,
            hash_contrasena=await self._hash.generar_hash(solicitud.contrasena.get_secret_value()),
        )
        guardado = await self._usuarios.guardar(usuario)
        if guardado.id is None:
            raise UsuarioNoEncontradoError()
        await self._usuarios.reemplazar_perfiles(guardado.id, solicitud.perfil_ids)
        self._registrar(actor_id, "crear_usuario", guardado.id)
        return await self._a_respuesta(guardado)

    async def actualizar(
        self,
        usuario_id: UUID,
        solicitud: SolicitudActualizarUsuarioAcceso,
        actor_id: UUID,
    ) -> RespuestaUsuarioAcceso:
        usuario = await self._obtener(usuario_id)
        if solicitud.correo is not None and solicitud.correo != usuario.correo:
            if await self._usuarios.existe_por_correo(solicitud.correo):
                raise CorreoDuplicadoError()
        if solicitud.activo is False:
            await self._impedir_quitar_ultimo_superadmin(usuario)
        usuario.actualizar_datos(solicitud.nombre_completo, solicitud.correo)
        if solicitud.activo is not None:
            usuario.definir_activo(solicitud.activo)
        if solicitud.contrasena is not None:
            usuario.cambiar_hash(
                await self._hash.generar_hash(solicitud.contrasena.get_secret_value())
            )
        guardado = await self._usuarios.guardar(usuario)
        self._registrar(actor_id, "actualizar_usuario", usuario_id)
        return await self._a_respuesta(guardado)

    async def reemplazar_perfiles(
        self,
        usuario_id: UUID,
        solicitud: SolicitudReemplazarPerfilesUsuario,
        actor_id: UUID,
    ) -> RespuestaUsuarioAcceso:
        usuario = await self._obtener(usuario_id)
        perfiles = await self._exigir_perfiles(solicitud.perfil_ids)
        conserva_superadmin = any(perfil.codigo == CODIGO_PERFIL_SUPERADMIN for perfil in perfiles)
        if usuario.activo and not conserva_superadmin:
            await self._impedir_quitar_ultimo_superadmin(usuario)
        await self._usuarios.reemplazar_perfiles(usuario_id, solicitud.perfil_ids)
        self._registrar(actor_id, "reemplazar_perfiles", usuario_id)
        return await self._a_respuesta(usuario)

    async def _obtener(self, usuario_id: UUID) -> Usuario:
        usuario = await self._usuarios.buscar_por_id(usuario_id)
        if usuario is None:
            raise UsuarioNoEncontradoError()
        return usuario

    async def _exigir_perfiles(self, perfil_ids: list[UUID]) -> list[Perfil]:
        perfiles = []
        vistos: set[UUID] = set()
        for perfil_id in perfil_ids:
            if perfil_id in vistos:
                continue
            perfil = await self._perfiles.buscar_por_id(perfil_id)
            if perfil is None:
                raise PerfilNoEncontradoError()
            perfiles.append(perfil)
            vistos.add(perfil_id)
        return perfiles

    async def _impedir_quitar_ultimo_superadmin(self, usuario: Usuario) -> None:
        if usuario.id is None:
            return
        bloqueados = await self._usuarios.bloquear_superadmins_activos()
        if usuario.id in bloqueados and len(bloqueados) <= 1:
            raise UltimoSuperadminError()

    async def _a_respuesta(self, usuario: Usuario) -> RespuestaUsuarioAcceso:
        if usuario.id is None:
            raise UsuarioNoEncontradoError()
        perfiles = await self._usuarios.obtener_perfiles(usuario.id)
        return MapperAccesos.usuario_a_respuesta(usuario, perfiles)

    @staticmethod
    def _registrar(actor_id: UUID, accion: str, afectado_id: UUID) -> None:
        logger.info(
            "Cambio de acceso actor=%s accion=%s afectado=%s",
            actor_id,
            accion,
            afectado_id,
        )
