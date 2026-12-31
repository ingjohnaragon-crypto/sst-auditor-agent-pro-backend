"""Pruebas de la semilla de perfiles equivalentes a los roles actuales."""

from collections.abc import AsyncIterator

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from src.domain.models.codigos_permiso import (
    ACCESOS_ADMINISTRAR,
    DIAGNOSTICO_EDITAR,
    EVIDENCIAS_DESCARGAR,
    PARAMETRICAS_PUBLICAR,
    PARAMETRICAS_VER,
)
from src.domain.models.perfil import CODIGO_PERFIL_SUPERADMIN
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
from src.infrastructure.database.semillas.perfiles_accesos import sembrar_perfiles_accesos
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


async def test_should_asignar_perfil_equivalente_sin_cambiar_hash(
    sesion: AsyncSession,
) -> None:
    repo_usuario = RepositorioUsuarioSQLAlchemy(sesion)
    auditor = await repo_usuario.guardar(
        Usuario.crear(
            nombre_completo="Auditor",
            correo="auditor@empresa.com",
            hash_contrasena="$2b$12$hashoriginal",
            rol=RolUsuario.AUDITOR_SST,
        )
    )
    consulta = await repo_usuario.guardar(
        Usuario.crear(
            nombre_completo="Consulta",
            correo="consulta@empresa.com",
            hash_contrasena="$2b$12$hashconsulta",
            rol=RolUsuario.CONSULTA,
        )
    )

    await sembrar_perfiles_accesos(sesion)

    assert auditor.id is not None
    assert consulta.id is not None
    auditor_recargado = await repo_usuario.buscar_por_id(auditor.id)
    consulta_recargado = await repo_usuario.buscar_por_id(consulta.id)
    assert auditor_recargado is not None
    assert consulta_recargado is not None
    assert auditor_recargado.hash_contrasena == "$2b$12$hashoriginal"
    assert consulta_recargado.hash_contrasena == "$2b$12$hashconsulta"

    permisos_auditor = await repo_usuario.obtener_permisos_efectivos(auditor.id)
    permisos_consulta = await repo_usuario.obtener_permisos_efectivos(consulta.id)
    perfiles_auditor = await repo_usuario.obtener_perfiles(auditor.id)

    assert DIAGNOSTICO_EDITAR in permisos_auditor
    assert ACCESOS_ADMINISTRAR not in permisos_auditor
    assert PARAMETRICAS_VER not in permisos_auditor
    assert PARAMETRICAS_PUBLICAR not in permisos_auditor
    assert PARAMETRICAS_VER not in permisos_consulta
    assert DIAGNOSTICO_EDITAR not in permisos_consulta
    assert EVIDENCIAS_DESCARGAR not in permisos_consulta
    assert {perfil.codigo for perfil in perfiles_auditor} == {"AUDITOR_SST"}


async def test_should_no_restaurar_permisos_when_se_repite_la_semilla(
    sesion: AsyncSession,
) -> None:
    await sembrar_perfiles_accesos(sesion)
    repo_perfil = RepositorioPerfilSQLAlchemy(sesion)
    repo_permiso_perfil = await repo_perfil.buscar_por_codigo("CONSULTA")
    assert repo_permiso_perfil is not None
    catalogo = await RepositorioPermisoSQLAlchemy(sesion).listar()
    solo_inicio = [permiso for permiso in catalogo if permiso.codigo == "inicio.ver"]
    repo_permiso_perfil.reemplazar_permisos(solo_inicio, catalogo)
    await repo_perfil.guardar(repo_permiso_perfil)

    await sembrar_perfiles_accesos(sesion)

    consulta = await repo_perfil.buscar_por_codigo("CONSULTA")
    superadmin = await repo_perfil.buscar_por_codigo(CODIGO_PERFIL_SUPERADMIN)
    assert consulta is not None
    assert superadmin is not None
    assert consulta.codigos_permiso() == ("inicio.ver",)
    assert ACCESOS_ADMINISTRAR in superadmin.codigos_permiso()
    assert PARAMETRICAS_VER in superadmin.codigos_permiso()
    assert PARAMETRICAS_PUBLICAR in superadmin.codigos_permiso()
    assert superadmin.es_sistema is True
