"""Pruebas de dominio de funcionalidades, permisos, perfiles y acceso efectivo."""

from uuid import uuid4

import pytest
from src.domain.exceptions.accesos import (
    PerfilDeSistemaError,
    PermisoDesconocidoError,
    PermisoReservadoError,
    PermisoVerRequeridoError,
)
from src.domain.models.funcionalidad import Funcionalidad
from src.domain.models.perfil import CODIGO_PERFIL_SUPERADMIN, Perfil, derivar_codigo_perfil
from src.domain.models.permiso import (
    CODIGO_ACCESOS_ADMINISTRAR,
    AccionPermiso,
    Permiso,
    construir_codigo_permiso,
)
from src.domain.models.usuario import RolUsuario, Usuario


def _permiso(
    funcionalidad: str,
    accion: str,
    *,
    reservado: bool = False,
) -> Permiso:
    return Permiso.crear(
        funcionalidad_id=uuid4(),
        funcionalidad_codigo=funcionalidad,
        accion=accion,
        reservado=reservado,
    )


def _usuario() -> Usuario:
    return Usuario.crear(
        nombre_completo="Ana Auditora",
        correo="ana@empresa.com",
        hash_contrasena="$2b$12$hashdeprueba",
        rol=RolUsuario.AUDITOR_SST,
    )


def test_should_construir_codigo_permiso_en_minusculas() -> None:
    assert construir_codigo_permiso("Diagnostico", "Editar") == "diagnostico.editar"
    assert AccionPermiso.ADMINISTRAR.value == "administrar"
    assert AccionPermiso.PUBLICAR.value == "publicar"


def test_should_crear_funcionalidad_con_codigo_estable() -> None:
    funcionalidad = Funcionalidad.crear(codigo="Diagnostico", nombre="Diagnóstico", orden=3)

    assert funcionalidad.codigo == "diagnostico"
    assert funcionalidad.nombre == "Diagnóstico"
    assert funcionalidad.orden == 3


def test_should_unir_permisos_de_dos_perfiles_sin_repetir() -> None:
    usuario = _usuario()
    usuario.asignar_acceso(
        perfiles=(),
        permisos=("diagnostico.ver", "diagnostico.editar", "diagnostico.ver"),
    )

    assert usuario.permisos == frozenset({"diagnostico.ver", "diagnostico.editar"})
    assert usuario.tiene_permiso("diagnostico.editar") is True
    assert usuario.tiene_permiso("accesos.administrar") is False


def test_should_dejar_sin_permisos_when_usuario_sin_perfiles() -> None:
    usuario = _usuario()

    assert usuario.permisos == frozenset()
    assert usuario.perfiles == ()
    assert usuario.tiene_permiso("diagnostico.ver") is False


def test_should_crear_usuario_sin_rol_heredado() -> None:
    usuario = Usuario.crear(
        nombre_completo="Nuevo Usuario",
        correo="nuevo@empresa.com",
        hash_contrasena="$2b$12$hashdeprueba",
    )

    assert usuario.rol is None


def test_should_rechazar_permiso_reservado_en_perfil_comun() -> None:
    perfil = Perfil.crear(codigo="AUDITOR_SST", nombre="Auditor SST")
    reservado = _permiso("accesos", "administrar", reservado=True)

    with pytest.raises(PermisoReservadoError) as error:
        perfil.reemplazar_permisos([reservado], catalogo=[reservado])

    assert error.value.code == "PERMISO_RESERVADO"


def test_should_rechazar_accion_sin_ver_de_la_funcionalidad() -> None:
    perfil = Perfil.crear(codigo="AUDITOR_SST", nombre="Auditor SST")
    ver = _permiso("diagnostico", "ver")
    editar = _permiso("diagnostico", "editar")

    with pytest.raises(PermisoVerRequeridoError) as error:
        perfil.reemplazar_permisos([editar], catalogo=[ver, editar])

    assert error.value.code == "PERMISO_VER_REQUERIDO"


def test_should_rechazar_permiso_desconocido() -> None:
    perfil = Perfil.crear(codigo="AUDITOR_SST", nombre="Auditor SST")
    ver = _permiso("diagnostico", "ver")
    desconocido = _permiso("inventado", "ver")

    with pytest.raises(PermisoDesconocidoError) as error:
        perfil.reemplazar_permisos([desconocido], catalogo=[ver])

    assert error.value.code == "PERMISO_DESCONOCIDO"


def test_should_asignar_permisos_when_incluye_ver() -> None:
    perfil = Perfil.crear(codigo="AUDITOR_SST", nombre="Auditor SST")
    ver = _permiso("diagnostico", "ver")
    editar = _permiso("diagnostico", "editar")

    perfil.reemplazar_permisos([ver, editar], catalogo=[ver, editar])

    assert perfil.codigos_permiso() == ("diagnostico.editar", "diagnostico.ver")


def test_should_impedir_editar_o_borrar_perfil_de_sistema() -> None:
    perfil = Perfil.crear(
        codigo=CODIGO_PERFIL_SUPERADMIN,
        nombre="Superadministrador",
        es_sistema=True,
    )
    permiso = _permiso("diagnostico", "ver")

    with pytest.raises(PerfilDeSistemaError) as editar:
        perfil.renombrar("Otro nombre")
    with pytest.raises(PerfilDeSistemaError) as permisos:
        perfil.reemplazar_permisos([permiso], catalogo=[permiso])
    with pytest.raises(PerfilDeSistemaError) as borrar:
        perfil.exigir_eliminable()

    assert editar.value.code == "PERFIL_DE_SISTEMA"
    assert permisos.value.code == "PERFIL_DE_SISTEMA"
    assert borrar.value.code == "PERFIL_DE_SISTEMA"


def test_should_permitir_acceso_administrar_solo_como_reservado() -> None:
    permiso = Permiso.crear(
        funcionalidad_id=uuid4(),
        funcionalidad_codigo="accesos",
        accion="administrar",
        reservado=True,
    )

    assert permiso.codigo == CODIGO_ACCESOS_ADMINISTRAR
    assert permiso.reservado is True


def test_should_derivar_codigo_perfil_when_nombre_con_tildes() -> None:
    assert derivar_codigo_perfil("Auditoría interna") == "AUDITORIA_INTERNA"
