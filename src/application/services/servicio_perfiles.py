"""Casos de uso de perfiles, permisos y catálogo de funcionalidades."""

import logging
from uuid import UUID

from src.application.dto.accesos import (
    RespuestaFuncionalidadAcceso,
    RespuestaPerfilAcceso,
    SolicitudActualizarPerfilAcceso,
    SolicitudCrearPerfilAcceso,
    SolicitudReemplazarPermisosPerfil,
)
from src.application.mappers.mapper_accesos import MapperAccesos
from src.domain.exceptions.accesos import (
    PerfilDuplicadoError,
    PerfilEnUsoError,
    PerfilNoEncontradoError,
    PermisoDesconocidoError,
)
from src.domain.models.perfil import Perfil, derivar_codigo_perfil
from src.domain.models.permiso import Permiso
from src.domain.repositories.repositorio_perfil import RepositorioPerfil
from src.domain.repositories.repositorio_permiso import RepositorioPermiso

logger = logging.getLogger(__name__)


class ServicioPerfiles:
    """Administra perfiles y consulta el catálogo de funcionalidades."""

    def __init__(
        self,
        repositorio_perfil: RepositorioPerfil,
        repositorio_permiso: RepositorioPermiso,
    ) -> None:
        self._perfiles = repositorio_perfil
        self._permisos = repositorio_permiso

    async def listar_funcionalidades(self) -> list[RespuestaFuncionalidadAcceso]:
        funcionalidades = await self._permisos.listar_funcionalidades()
        permisos = await self._permisos.listar()
        return MapperAccesos.funcionalidades_a_respuesta(funcionalidades, permisos)

    async def listar(self) -> list[RespuestaPerfilAcceso]:
        perfiles = await self._perfiles.listar()
        respuestas: list[RespuestaPerfilAcceso] = []
        for perfil in perfiles:
            respuestas.append(await self._a_respuesta(perfil))
        return respuestas

    async def crear(
        self, solicitud: SolicitudCrearPerfilAcceso, actor_id: UUID
    ) -> RespuestaPerfilAcceso:
        if await self._perfiles.buscar_por_nombre(solicitud.nombre) is not None:
            raise PerfilDuplicadoError()
        codigo = derivar_codigo_perfil(solicitud.nombre)
        if await self._perfiles.buscar_por_codigo(codigo) is not None:
            raise PerfilDuplicadoError()
        perfil = Perfil.crear(
            codigo=codigo,
            nombre=solicitud.nombre,
            descripcion=solicitud.descripcion,
        )
        catalogo = await self._permisos.listar()
        perfil.reemplazar_permisos(
            self._permisos_desde_codigos(solicitud.permisos, catalogo),
            catalogo,
        )
        guardado = await self._perfiles.guardar(perfil)
        if guardado.id is None:
            raise PerfilNoEncontradoError()
        self._registrar(actor_id, "crear_perfil", guardado.id)
        return await self._a_respuesta(guardado)

    async def actualizar(
        self,
        perfil_id: UUID,
        solicitud: SolicitudActualizarPerfilAcceso,
        actor_id: UUID,
    ) -> RespuestaPerfilAcceso:
        perfil = await self._obtener(perfil_id)
        if solicitud.nombre is not None:
            duplicado = await self._perfiles.buscar_por_nombre(solicitud.nombre)
            if duplicado is not None and duplicado.id != perfil.id:
                raise PerfilDuplicadoError()
            perfil.renombrar(solicitud.nombre, solicitud.descripcion)
        elif solicitud.descripcion is not None:
            perfil.renombrar(perfil.nombre, solicitud.descripcion)
        guardado = await self._perfiles.guardar(perfil)
        self._registrar(actor_id, "actualizar_perfil", perfil_id)
        return await self._a_respuesta(guardado)

    async def reemplazar_permisos(
        self,
        perfil_id: UUID,
        solicitud: SolicitudReemplazarPermisosPerfil,
        actor_id: UUID,
    ) -> RespuestaPerfilAcceso:
        perfil = await self._obtener(perfil_id)
        catalogo = await self._permisos.listar()
        perfil.reemplazar_permisos(
            self._permisos_desde_codigos(solicitud.permisos, catalogo),
            catalogo,
        )
        guardado = await self._perfiles.guardar(perfil)
        self._registrar(actor_id, "reemplazar_permisos", perfil_id)
        return await self._a_respuesta(guardado)

    async def borrar(self, perfil_id: UUID, actor_id: UUID) -> None:
        perfil = await self._obtener(perfil_id)
        perfil.exigir_eliminable()
        if await self._perfiles.contar_usuarios(perfil_id) > 0:
            raise PerfilEnUsoError()
        await self._perfiles.borrar(perfil_id)
        self._registrar(actor_id, "borrar_perfil", perfil_id)

    async def _obtener(self, perfil_id: UUID) -> Perfil:
        perfil = await self._perfiles.buscar_por_id(perfil_id)
        if perfil is None:
            raise PerfilNoEncontradoError()
        return perfil

    async def _a_respuesta(self, perfil: Perfil) -> RespuestaPerfilAcceso:
        if perfil.id is None:
            raise PerfilNoEncontradoError()
        total = await self._perfiles.contar_usuarios(perfil.id)
        return MapperAccesos.perfil_a_respuesta(perfil, total)

    @staticmethod
    def _permisos_desde_codigos(codigos: list[str], catalogo: list[Permiso]) -> list[Permiso]:
        por_codigo = {permiso.codigo: permiso for permiso in catalogo}
        seleccion: list[Permiso] = []
        for codigo in codigos:
            permiso = por_codigo.get(codigo)
            if permiso is None:
                raise PermisoDesconocidoError(f"El permiso '{codigo}' no existe")
            seleccion.append(permiso)
        return seleccion

    @staticmethod
    def _registrar(actor_id: UUID, accion: str, afectado_id: UUID) -> None:
        logger.info(
            "Cambio de acceso actor=%s accion=%s afectado=%s",
            actor_id,
            accion,
            afectado_id,
        )
