"""Pruebas de la carga idempotente del catálogo de accesos."""

from collections.abc import AsyncIterator

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from src.domain.models.codigos_permiso import ACCESOS_ADMINISTRAR, CODIGOS_PERMISO
from src.infrastructure.database.base import Base
from src.infrastructure.database.modelos import (  # noqa: F401 — registra tablas
    FuncionalidadORM,
    PermisoORM,
)
from src.infrastructure.database.semillas.catalogo_accesos import (
    CATALOGO_FUNCIONALIDADES,
    cargar_catalogo_accesos,
)
from src.infrastructure.repositories.repositorio_permiso_sqlalchemy import (
    RepositorioPermisoSQLAlchemy,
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


async def test_should_cargar_once_funcionalidades_con_acciones_del_catalogo(
    sesion: AsyncSession,
) -> None:
    total_funcionalidades, total_permisos = await cargar_catalogo_accesos(sesion)
    repositorio = RepositorioPermisoSQLAlchemy(sesion)
    funcionalidades = await repositorio.listar_funcionalidades()
    permisos = await repositorio.listar()

    assert total_funcionalidades == 11
    assert len(funcionalidades) == 11
    assert {item.codigo for item in funcionalidades} == {
        definicion.codigo for definicion in CATALOGO_FUNCIONALIDADES
    }
    assert total_permisos == len(CODIGOS_PERMISO)
    assert {permiso.codigo for permiso in permisos} == set(CODIGOS_PERMISO)
    reservados = [permiso.codigo for permiso in permisos if permiso.reservado]
    assert reservados == [ACCESOS_ADMINISTRAR]


async def test_should_no_duplicar_filas_when_cargar_dos_veces(sesion: AsyncSession) -> None:
    primera = await cargar_catalogo_accesos(sesion)
    segunda = await cargar_catalogo_accesos(sesion)

    assert primera == segunda
    assert primera == (11, len(CODIGOS_PERMISO))


def test_should_existir_cada_constante_de_dominio_en_el_catalogo() -> None:
    esperados = {
        f"{definicion.codigo}.{accion}"
        for definicion in CATALOGO_FUNCIONALIDADES
        for accion in definicion.acciones
    }

    assert set(CODIGOS_PERMISO) == esperados
