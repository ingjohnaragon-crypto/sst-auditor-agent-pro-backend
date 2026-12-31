"""Dependencias del servicio de indicadores SST."""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.services.servicio_indicadores_sst import ServicioIndicadoresSst
from src.domain.repositories.repositorio_empresa import RepositorioEmpresa
from src.domain.repositories.repositorio_parametro_normativo import RepositorioParametroNormativo
from src.domain.repositories.repositorio_periodos_indicador import RepositorioPeriodosIndicador
from src.infrastructure.database.sesion import obtener_sesion
from src.infrastructure.repositories.repositorio_parametro_normativo_sqlalchemy import (
    RepositorioParametroNormativoSQLAlchemy,
)
from src.infrastructure.repositories.repositorio_periodos_indicador_sqlalchemy import (
    RepositorioPeriodosIndicadorSQLAlchemy,
)
from src.presentation.dependencies.autoevaluacion import obtener_repositorio_empresa


def obtener_repositorio_periodos_indicador(
    sesion: AsyncSession = Depends(obtener_sesion),
) -> RepositorioPeriodosIndicador:
    return RepositorioPeriodosIndicadorSQLAlchemy(sesion)


def obtener_repositorio_parametro_indicadores(
    sesion: AsyncSession = Depends(obtener_sesion),
) -> RepositorioParametroNormativo:
    return RepositorioParametroNormativoSQLAlchemy(sesion)


def obtener_servicio_indicadores(
    repositorio_empresa: RepositorioEmpresa = Depends(obtener_repositorio_empresa),
    repositorio_periodos: RepositorioPeriodosIndicador = Depends(
        obtener_repositorio_periodos_indicador
    ),
    repositorio_parametro: RepositorioParametroNormativo = Depends(
        obtener_repositorio_parametro_indicadores
    ),
) -> ServicioIndicadoresSst:
    return ServicioIndicadoresSst(
        repositorio_empresa=repositorio_empresa,
        repositorio_periodos=repositorio_periodos,
        repositorio_parametro=repositorio_parametro,
    )
