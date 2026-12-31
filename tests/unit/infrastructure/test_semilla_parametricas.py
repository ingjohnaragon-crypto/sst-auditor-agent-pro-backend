"""Semilla idempotente de paramétricas GTC 45."""

from collections.abc import AsyncIterator
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from src.application.services.cargar_escalas_gtc45 import cargar_escalas_gtc45
from src.application.services.cargar_parametrica_indicadores import (
    cargar_parametrica_indicadores,
)
from src.application.services.cargar_parametrica_res312 import cargar_parametrica_res312
from src.domain.models.escalas_gtc45 import CODIGO_GTC45_ND
from src.domain.models.parametricas_res312 import CODIGO_RES312_UMBRALES
from src.domain.models.vigencia_parametro import VigenciaParametro
from src.infrastructure.database.base import Base
from src.infrastructure.database.modelos import (  # noqa: F401 — registra tablas
    ParametroNormativoORM,
    VigenciaParametroORM,
)
from src.infrastructure.database.semillas.semilla_parametricas import (
    sembrar_parametricas_gtc45,
    sembrar_parametricas_indicadores,
    sembrar_parametricas_res312,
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


async def test_should_crear_cinco_vigencias_when_semilla(sesion: AsyncSession) -> None:
    creados, omitidos = await sembrar_parametricas_gtc45(sesion)
    assert creados == 5
    assert omitidos == 0
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    escalas = await cargar_escalas_gtc45(repo, date(2026, 1, 1))
    assert escalas.nd == frozenset({10, 6, 2, 0})


async def test_should_omitir_when_semilla_se_repite(sesion: AsyncSession) -> None:
    await sembrar_parametricas_gtc45(sesion)
    creados, omitidos = await sembrar_parametricas_gtc45(sesion)
    assert creados == 0
    assert omitidos == 5


async def test_should_ignorar_constante_when_vigencia_sembrada(
    sesion: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await sembrar_parametricas_gtc45(sesion)
    monkeypatch.setattr(
        "src.domain.models.escalas_gtc45.ND_VALIDOS",
        frozenset({99}),
    )
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    escalas = await cargar_escalas_gtc45(repo, date(2026, 1, 1))
    assert 10 in escalas.nd
    assert 99 not in escalas.nd


async def test_should_no_pisar_vigencia_publicada_when_resembrar(
    sesion: AsyncSession,
) -> None:
    await sembrar_parametricas_gtc45(sesion)
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    parametro = await repo.buscar_por_codigo(CODIGO_GTC45_ND)
    assert parametro is not None and parametro.id is not None
    await repo.publicar(
        parametro.id,
        VigenciaParametro.crear(
            parametro_id=parametro.id,
            vigencia_desde=date(2026, 1, 1),
            valor=[10, 6, 5, 2, 0],
        ),
    )
    await sembrar_parametricas_gtc45(sesion)
    escalas = await cargar_escalas_gtc45(repo, date(2026, 6, 1))
    assert 5 in escalas.nd
    escalas_anteriores = await cargar_escalas_gtc45(repo, date(2025, 12, 31))
    assert 5 not in escalas_anteriores.nd


async def test_should_crear_tres_vigencias_res312_when_semilla(
    sesion: AsyncSession,
) -> None:
    creados, omitidos = await sembrar_parametricas_res312(sesion)
    assert creados == 3
    assert omitidos == 0
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    parametrica = await cargar_parametrica_res312(repo, date(2026, 1, 1))
    assert parametrica.pesos["1.1.1"] == Decimal("0.5")
    assert parametrica.umbral_plan_mejora == Decimal("85")
    assert "TABLA_60" in {p.codigo for p in parametrica.mapa_perfil.perfiles}


async def test_should_omitir_res312_when_semilla_se_repite(sesion: AsyncSession) -> None:
    await sembrar_parametricas_res312(sesion)
    creados, omitidos = await sembrar_parametricas_res312(sesion)
    assert creados == 0
    assert omitidos == 3


async def test_should_no_pisar_umbral_publicado_when_resembrar_res312(
    sesion: AsyncSession,
) -> None:
    await sembrar_parametricas_res312(sesion)
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    parametro = await repo.buscar_por_codigo(CODIGO_RES312_UMBRALES)
    assert parametro is not None and parametro.id is not None
    await repo.publicar(
        parametro.id,
        VigenciaParametro.crear(
            parametro_id=parametro.id,
            vigencia_desde=date(2026, 1, 1),
            valor={
                "critico_menor_que": 60,
                "moderadamente_aceptable_desde": 60,
                "moderadamente_aceptable_hasta": 90,
                "aceptable_mayor_que": 90,
                "umbral_plan_mejora": 90,
            },
        ),
    )
    await sembrar_parametricas_res312(sesion)
    parametrica = await cargar_parametrica_res312(repo, date(2026, 6, 1))
    assert parametrica.umbral_plan_mejora == Decimal("90")


async def test_should_crear_dos_vigencias_indicadores_when_semilla(
    sesion: AsyncSession,
) -> None:
    creados, omitidos = await sembrar_parametricas_indicadores(sesion)
    assert creados == 2
    assert omitidos == 0
    repo = RepositorioParametroNormativoSQLAlchemy(sesion)
    parametrica = await cargar_parametrica_indicadores(repo, date(2026, 1, 1))
    assert parametrica.factor == Decimal("240000")


async def test_should_omitir_indicadores_when_semilla_se_repite(
    sesion: AsyncSession,
) -> None:
    await sembrar_parametricas_indicadores(sesion)
    creados, omitidos = await sembrar_parametricas_indicadores(sesion)
    assert creados == 0
    assert omitidos == 2
