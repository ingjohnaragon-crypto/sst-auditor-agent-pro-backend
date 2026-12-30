"""Pruebas de persistencia de perfiles, permisos y acceso efectivo."""

from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from src.domain.models.funcionalidad import Funcionalidad
from src.domain.models.perfil import Perfil
from src.domain.models.permiso import Permiso
from src.domain.models.usuario import RolUsuario, Usuario
from src.infrastructure.database.base import Base
from src.infrastructure.database.modelos import (  # noqa: F401 — registra tablas
    FuncionalidadORM,
    PerfilORM,
    PerfilPermisoORM,
    PermisoORM,
    UsuarioORM,
    UsuarioPerfilORM,
)
from src.infrastructure.repositories.repositorio_perfil_sqlalchemy import (
    RepositorioPerfilSQLAlchemy,
)
from src.infrastructure.repositories.repositorio_permiso_sqlalchemy import (
    RepositorioPermisoSQLAlchemy,
)
from src.infrastructure.repositories.repositorio_usuario_sqlalchemy import (
    RepositorioUsuarioSQLAlchemy,
)


@pytest.fixture
async def sesion() -> AsyncIterator[AsyncSession]:
    motor = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
    async with motor.begin() as conexion:
        await conexion.run_sync(Base.metadata.create_all)
    fabrica = async_sessionmaker(motor, expire_on_commit=False)
    async with fabrica() as sesion_activa:
        yield sesion_activa
    await motor.dispose()


async def _sembrar_permisos(sesion: AsyncSession) -> tuple[Permiso, Permiso, Permiso]:
    repo = RepositorioPermisoSQLAlchemy(sesion)
    diagnostico = await repo.guardar_funcionalidad(
        Funcionalidad.crear(codigo="diagnostico", nombre="Diagnóstico", orden=1)
    )
    evidencias = await repo.guardar_funcionalidad(
        Funcionalidad.crear(codigo="evidencias", nombre="Evidencias", orden=2)
    )
    assert diagnostico.id is not None
    assert evidencias.id is not None
    ver = await repo.guardar(
        Permiso.crear(
            funcionalidad_id=diagnostico.id,
            funcionalidad_codigo="diagnostico",
            accion="ver",
        )
    )
    editar = await repo.guardar(
        Permiso.crear(
            funcionalidad_id=diagnostico.id,
            funcionalidad_codigo="diagnostico",
            accion="editar",
        )
    )
    evidencias_ver = await repo.guardar(
        Permiso.crear(
            funcionalidad_id=evidencias.id,
            funcionalidad_codigo="evidencias",
            accion="ver",
        )
    )
    return ver, editar, evidencias_ver


async def test_should_devolver_union_de_permisos_de_dos_perfiles(
    sesion: AsyncSession,
) -> None:
    ver, editar, evidencias_ver = await _sembrar_permisos(sesion)
    repo_perfil = RepositorioPerfilSQLAlchemy(sesion)
    repo_usuario = RepositorioUsuarioSQLAlchemy(sesion)

    auditor = Perfil.crear(codigo="AUDITOR_SST", nombre="Auditor SST")
    auditor.reemplazar_permisos([ver, editar], catalogo=[ver, editar, evidencias_ver])
    consulta = Perfil.crear(codigo="CONSULTA", nombre="Consulta")
    consulta.reemplazar_permisos([ver, evidencias_ver], catalogo=[ver, editar, evidencias_ver])
    auditor = await repo_perfil.guardar(auditor)
    consulta = await repo_perfil.guardar(consulta)
    assert auditor.id is not None
    assert consulta.id is not None

    usuario = await repo_usuario.guardar(
        Usuario.crear(
            nombre_completo="Ana Auditora",
            correo="ana@empresa.com",
            hash_contrasena="$2b$12$hashalmacenado",
            rol=RolUsuario.AUDITOR_SST,
        )
    )
    assert usuario.id is not None
    await repo_usuario.reemplazar_perfiles(usuario.id, [auditor.id, consulta.id])

    permisos = await repo_usuario.obtener_permisos_efectivos(usuario.id)
    perfiles = await repo_usuario.obtener_perfiles(usuario.id)

    assert permisos == frozenset({"diagnostico.ver", "diagnostico.editar", "evidencias.ver"})
    assert {perfil.codigo for perfil in perfiles} == {"AUDITOR_SST", "CONSULTA"}
    perfiles_sesion, permisos_sesion = await repo_usuario.obtener_acceso_sesion(usuario.id)
    assert permisos_sesion == permisos
    assert {perfil.codigo for perfil in perfiles_sesion} == {"AUDITOR_SST", "CONSULTA"}


async def test_should_devolver_vacio_when_usuario_sin_perfiles(sesion: AsyncSession) -> None:
    repo_usuario = RepositorioUsuarioSQLAlchemy(sesion)
    usuario = await repo_usuario.guardar(
        Usuario.crear(
            nombre_completo="Sin perfil",
            correo="sin@empresa.com",
            hash_contrasena="$2b$12$hashalmacenado",
        )
    )
    assert usuario.id is not None

    assert await repo_usuario.obtener_permisos_efectivos(usuario.id) == frozenset()
    assert await repo_usuario.obtener_perfiles(usuario.id) == []
    assert usuario.rol is None


async def test_should_contar_usuarios_de_un_perfil(sesion: AsyncSession) -> None:
    repo_perfil = RepositorioPerfilSQLAlchemy(sesion)
    repo_usuario = RepositorioUsuarioSQLAlchemy(sesion)
    perfil = await repo_perfil.guardar(Perfil.crear(codigo="CONSULTA", nombre="Consulta"))
    assert perfil.id is not None
    usuario = await repo_usuario.guardar(
        Usuario.crear(
            nombre_completo="Consulta",
            correo="consulta@empresa.com",
            hash_contrasena="$2b$12$hashalmacenado",
            rol=RolUsuario.CONSULTA,
        )
    )
    assert usuario.id is not None
    await repo_usuario.reemplazar_perfiles(usuario.id, [perfil.id])

    assert await repo_perfil.contar_usuarios(perfil.id) == 1
    assert await repo_perfil.buscar_por_id(uuid4()) is None
