"""Dependencias FastAPI de parámetros normativos."""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.services.servicio_parametricas import ServicioParametricas
from src.domain.exceptions.autoevaluacion import AccesoDenegadoError
from src.domain.exceptions.parametricas import DatosParametroInvalidosError
from src.domain.models.codigos_permiso import (
    DIAGNOSTICO_VER,
    INDICADORES_VER,
    MATRIZ_RIESGOS_VER,
)
from src.domain.models.usuario import Usuario
from src.domain.repositories.repositorio_parametro_normativo import RepositorioParametroNormativo
from src.infrastructure.database.sesion import obtener_sesion
from src.infrastructure.repositories.repositorio_parametro_normativo_sqlalchemy import (
    RepositorioParametroNormativoSQLAlchemy,
)
from src.presentation.dependencies.autenticacion import obtener_usuario_actual

PERMISO_VIGENTES_POR_NORMA: dict[str, str] = {
    "GTC45": MATRIZ_RIESGOS_VER,
    "RES312": DIAGNOSTICO_VER,
    "INDICADORES": INDICADORES_VER,
}


def obtener_repositorio_parametro(
    sesion: AsyncSession = Depends(obtener_sesion),
) -> RepositorioParametroNormativo:
    return RepositorioParametroNormativoSQLAlchemy(sesion)


def obtener_servicio_parametricas(
    repositorio: RepositorioParametroNormativo = Depends(obtener_repositorio_parametro),
) -> ServicioParametricas:
    return ServicioParametricas(repositorio)


async def requerir_permiso_vigentes(
    norma: str,
    usuario: Usuario = Depends(obtener_usuario_actual),
) -> Usuario:
    """Exige el permiso ver del módulo que consume la norma."""
    codigo = PERMISO_VIGENTES_POR_NORMA.get(norma.strip().upper())
    if codigo is None:
        raise DatosParametroInvalidosError(
            "La norma de origen debe ser una de GTC45, INDICADORES, RES312"
        )
    if usuario.tiene_permiso(codigo):
        return usuario
    raise AccesoDenegadoError()


requerir_permiso_vigentes.permiso_requerido = MATRIZ_RIESGOS_VER  # type: ignore[attr-defined]
