"""Transformación de usuarios, perfiles y catálogo a DTOs de accesos."""

from src.application.dto.accesos import (
    RespuestaFuncionalidadAcceso,
    RespuestaPerfilAcceso,
    RespuestaPerfilAsignado,
    RespuestaPermisoCatalogo,
    RespuestaUsuarioAcceso,
)
from src.domain.exceptions.accesos import DatosAccesoInvalidosError
from src.domain.models.funcionalidad import Funcionalidad
from src.domain.models.perfil import Perfil, PerfilAsignado
from src.domain.models.permiso import Permiso
from src.domain.models.usuario import Usuario


class MapperAccesos:
    """Mapper estático dominio → DTO de administración de accesos."""

    @staticmethod
    def usuario_a_respuesta(
        usuario: Usuario, perfiles: list[PerfilAsignado] | tuple[PerfilAsignado, ...]
    ) -> RespuestaUsuarioAcceso:
        if usuario.id is None:
            raise DatosAccesoInvalidosError("El usuario aún no está persistido")
        return RespuestaUsuarioAcceso(
            id=usuario.id,
            nombre_completo=usuario.nombre_completo,
            correo=usuario.correo,
            activo=usuario.activo,
            perfiles=[
                RespuestaPerfilAsignado(id=perfil.id, codigo=perfil.codigo, nombre=perfil.nombre)
                for perfil in sorted(perfiles, key=lambda item: item.nombre)
            ],
            fecha_creacion=usuario.fecha_creacion,
        )

    @staticmethod
    def perfil_a_respuesta(perfil: Perfil, total_usuarios: int) -> RespuestaPerfilAcceso:
        if perfil.id is None:
            raise DatosAccesoInvalidosError("El perfil aún no está persistido")
        return RespuestaPerfilAcceso(
            id=perfil.id,
            codigo=perfil.codigo,
            nombre=perfil.nombre,
            descripcion=perfil.descripcion,
            es_sistema=perfil.es_sistema,
            permisos=list(perfil.codigos_permiso()),
            total_usuarios=total_usuarios,
        )

    @staticmethod
    def funcionalidades_a_respuesta(
        funcionalidades: list[Funcionalidad],
        permisos: list[Permiso],
    ) -> list[RespuestaFuncionalidadAcceso]:
        por_funcionalidad: dict[str, list[Permiso]] = {}
        for permiso in permisos:
            por_funcionalidad.setdefault(permiso.funcionalidad_codigo, []).append(permiso)
        return [
            RespuestaFuncionalidadAcceso(
                codigo=funcionalidad.codigo,
                nombre=funcionalidad.nombre,
                permisos=[
                    RespuestaPermisoCatalogo(
                        codigo=permiso.codigo,
                        accion=permiso.accion,
                        reservado=permiso.reservado,
                    )
                    for permiso in sorted(
                        por_funcionalidad.get(funcionalidad.codigo, []),
                        key=lambda item: item.codigo,
                    )
                ],
            )
            for funcionalidad in funcionalidades
        ]
