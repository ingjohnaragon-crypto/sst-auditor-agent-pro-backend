"""Pruebas de persistencia de parámetros normativos y vigencias."""

from collections.abc import AsyncIterator
from datetime import date
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from src.domain.exceptions.parametricas import (
    ParametroNoEncontradoError,
    VigenciaDesdeInvalidaError,
    VigenciaEnUsoError,
    VigenciaNoEncontradaError,
)
from src.domain.models.parametro_normativo import ParametroNormativo
from src.domain.models.vigencia_parametro import VigenciaParametro
from src.infrastructure.database.base import Base
from src.infrastructure.database.modelos import (  # noqa: F401 — registra tablas
    AutoevaluacionORM,
    EvaluacionRiesgoORM,
    ParametroNormativoORM,
    PeriodoIndicadorORM,
    VigenciaParametroORM,
)
from src.infrastructure.repositories.repositorio_parametro_normativo_sqlalchemy import (
    RepositorioParametroNormativoSQLAlchemy,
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


async def _guardar_parametro(
    repo: RepositorioParametroNormativoSQLAlchemy,
    codigo: str = "gtc45.nd",
    norma: str = "GTC45",
) -> ParametroNormativo:
    return await repo.guardar_parametro(
        ParametroNormativo.crear(codigo=codigo, norma_origen=norma, nombre=codigo)
    )


async def test_should_guardar_y_buscar_parametro_por_codigo(sesion: AsyncSession) -> None:
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    guardado = await _guardar_parametro(repo)
    encontrado = await repo.buscar_por_codigo("gtc45.nd")
    assert guardado.id is not None
    assert encontrado is not None
    assert encontrado.id == guardado.id
    assert encontrado.norma_origen == "GTC45"


async def test_should_listar_parametros_por_norma(sesion: AsyncSession) -> None:
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    await _guardar_parametro(repo, "gtc45.nd", "GTC45")
    await _guardar_parametro(repo, "gtc45.ne", "GTC45")
    await _guardar_parametro(repo, "res312.pesos", "RES312")
    lista = await repo.listar_por_norma("GTC45")
    assert [item.codigo for item in lista] == ["gtc45.nd", "gtc45.ne"]


async def test_should_publicar_primera_vigencia_abierta(sesion: AsyncSession) -> None:
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    parametro = await _guardar_parametro(repo)
    assert parametro.id is not None
    vigencia = await repo.publicar(
        parametro.id,
        VigenciaParametro.crear(
            parametro_id=parametro.id,
            vigencia_desde=date(2026, 1, 1),
            valor=[10, 6, 2, 0],
        ),
    )
    activa = await repo.obtener_vigencia_activa(parametro.id, date(2026, 3, 1))
    assert vigencia.id is not None
    assert activa is not None
    assert activa.id == vigencia.id
    assert activa.valor == [10, 6, 2, 0]


async def test_should_cerrar_vigencia_anterior_al_publicar(sesion: AsyncSession) -> None:
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    parametro = await _guardar_parametro(repo)
    assert parametro.id is not None
    primera = await repo.publicar(
        parametro.id,
        VigenciaParametro.crear(
            parametro_id=parametro.id,
            vigencia_desde=date(2026, 1, 1),
            valor=[10, 6, 2, 0],
        ),
    )
    segunda = await repo.publicar(
        parametro.id,
        VigenciaParametro.crear(
            parametro_id=parametro.id,
            vigencia_desde=date(2026, 7, 1),
            valor=[10, 6, 2],
        ),
    )
    historial = await repo.listar_historial(parametro.id)
    activa_junio = await repo.obtener_vigencia_activa(parametro.id, date(2026, 6, 30))
    activa_julio = await repo.obtener_vigencia_activa(parametro.id, date(2026, 7, 1))
    assert len(historial) == 2
    assert historial[0].id == primera.id
    assert historial[0].vigencia_hasta == date(2026, 6, 30)
    assert activa_junio is not None and activa_junio.id == primera.id
    assert activa_julio is not None and activa_julio.id == segunda.id


async def test_should_rechazar_publicacion_solapada(sesion: AsyncSession) -> None:
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    parametro = await _guardar_parametro(repo)
    assert parametro.id is not None
    await repo.publicar(
        parametro.id,
        VigenciaParametro.crear(
            parametro_id=parametro.id,
            vigencia_desde=date(2026, 1, 1),
            valor=[10, 6, 2, 0],
        ),
    )
    with pytest.raises(VigenciaDesdeInvalidaError):
        await repo.publicar(
            parametro.id,
            VigenciaParametro.crear(
                parametro_id=parametro.id,
                vigencia_desde=date(2026, 1, 1),
                valor=[10, 6],
            ),
        )


async def test_should_impedir_actualizar_valor_de_vigencia_en_uso(
    sesion: AsyncSession,
) -> None:
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    parametro = await _guardar_parametro(repo)
    assert parametro.id is not None
    vigencia = await repo.publicar(
        parametro.id,
        VigenciaParametro.crear(
            parametro_id=parametro.id,
            vigencia_desde=date(2026, 1, 1),
            valor=[10, 6, 2, 0],
        ),
    )
    assert vigencia.id is not None
    await repo.marcar_uso(vigencia.id)
    with pytest.raises(VigenciaEnUsoError):
        await repo.actualizar_valor(vigencia.id, [10, 6])


async def test_should_devolver_none_si_no_hay_vigencia_activa(sesion: AsyncSession) -> None:
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    parametro = await _guardar_parametro(repo)
    assert parametro.id is not None
    await repo.publicar(
        parametro.id,
        VigenciaParametro.crear(
            parametro_id=parametro.id,
            vigencia_desde=date(2026, 7, 1),
            valor=[10, 6, 2, 0],
        ),
    )
    assert await repo.obtener_vigencia_activa(parametro.id, date(2026, 1, 1)) is None


async def test_should_buscar_parametro_por_id_y_actualizar_nombre(
    sesion: AsyncSession,
) -> None:
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    guardado = await _guardar_parametro(repo)
    assert guardado.id is not None
    encontrado = await repo.buscar_por_id(guardado.id)
    assert encontrado is not None
    encontrado.nombre = "ND actualizado"
    actualizado = await repo.guardar_parametro(encontrado)
    assert actualizado.nombre == "ND actualizado"
    assert await repo.buscar_por_id(uuid4()) is None
    assert await repo.buscar_por_codigo("no.existe") is None


async def test_should_actualizar_valor_si_la_vigencia_no_esta_en_uso(
    sesion: AsyncSession,
) -> None:
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    parametro = await _guardar_parametro(repo)
    assert parametro.id is not None
    vigencia = await repo.publicar(
        parametro.id,
        VigenciaParametro.crear(
            parametro_id=parametro.id,
            vigencia_desde=date(2026, 1, 1),
            valor=[10, 6, 2, 0],
        ),
    )
    assert vigencia.id is not None
    actualizada = await repo.actualizar_valor(vigencia.id, [10, 6])
    assert actualizada.valor == [10, 6]
    buscada = await repo.buscar_vigencia_por_id(vigencia.id)
    assert buscada is not None
    assert buscada.valor == [10, 6]
    assert await repo.esta_usada(vigencia.id) is False
    await repo.marcar_uso(vigencia.id)
    assert await repo.esta_usada(vigencia.id) is True


async def test_should_lanzar_si_la_vigencia_no_existe(sesion: AsyncSession) -> None:
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    inexistente = uuid4()
    with pytest.raises(VigenciaNoEncontradaError):
        await repo.actualizar_valor(inexistente, [1])
    with pytest.raises(VigenciaNoEncontradaError):
        await repo.marcar_uso(inexistente)
    with pytest.raises(VigenciaNoEncontradaError):
        await repo.esta_usada(inexistente)
    assert await repo.buscar_vigencia_por_id(inexistente) is None


async def test_should_listar_todos_los_parametros(sesion: AsyncSession) -> None:
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    await _guardar_parametro(repo, "gtc45.nd")
    await _guardar_parametro(repo, "res312.pesos", norma="RES312")

    listado = await repo.listar()

    assert [item.codigo for item in listado] == ["gtc45.nd", "res312.pesos"]


async def test_should_contar_impacto_en_cero_sin_evaluaciones(sesion: AsyncSession) -> None:
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    parametro = await _guardar_parametro(repo, "gtc45.nd")
    assert parametro.id is not None
    vigencia = await repo.publicar(
        parametro.id,
        VigenciaParametro.crear(parametro.id, date(2012, 1, 1), [10, 6, 2, 0]),
    )
    assert vigencia.id is not None

    impacto = await repo.contar_impacto("gtc45.nd", vigencia.id)

    assert impacto == (0, 0, 0)


async def test_should_lanzar_si_el_parametro_no_existe_al_publicar(
    sesion: AsyncSession,
) -> None:
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    inexistente = uuid4()
    with pytest.raises(ParametroNoEncontradoError):
        await repo.publicar(
            inexistente,
            VigenciaParametro.crear(
                parametro_id=inexistente,
                vigencia_desde=date(2026, 1, 1),
                valor=[1],
            ),
        )
