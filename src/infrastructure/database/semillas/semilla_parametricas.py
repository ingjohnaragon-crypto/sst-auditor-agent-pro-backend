"""Semilla idempotente de parámetros GTC 45, Res. 0312, indicadores y su primera vigencia."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.models.escalas_gtc45 import (
    BANDAS_NP_SEMILLA,
    CODIGO_GTC45_BANDAS_NP,
    CODIGO_GTC45_NC,
    CODIGO_GTC45_ND,
    CODIGO_GTC45_NE,
    CODIGO_GTC45_UMBRALES_NR,
    UMBRALES_NR_SEMILLA,
)
from src.domain.models.gtc45 import NC_VALIDOS, ND_VALIDOS, NE_VALIDOS
from src.domain.models.parametricas_indicadores import (
    CODIGO_INDICADORES_FACTOR,
    CODIGO_INDICADORES_SENTIDOS,
    SENTIDOS_META_SEMILLA,
)
from src.domain.models.parametricas_res312 import (
    CODIGO_RES312_PERFILES,
    CODIGO_RES312_PESOS,
    CODIGO_RES312_UMBRALES,
    UMBRALES_RES312_SEMILLA,
    perfiles_para_semilla,
)
from src.domain.models.parametro_normativo import ParametroNormativo
from src.domain.models.vigencia_parametro import VigenciaParametro
from src.domain.services.calculos_estadisticos_sst import FACTOR_NORMALIZACION_SST
from src.infrastructure.repositories.repositorio_parametro_normativo_sqlalchemy import (
    RepositorioParametroNormativoSQLAlchemy,
)

VIGENCIA_DESDE_SEMILLA = date(2012, 1, 1)
VIGENCIA_DESDE_RES312 = date(2019, 1, 1)
VIGENCIA_DESDE_INDICADORES = date(2015, 5, 26)

_RAIZ_REPO = Path(__file__).resolve().parents[4]
_RUTA_ESTANDARES = _RAIZ_REPO / "scripts" / "datos" / "estandares_minimos_res312.json"
_RUTA_PERFILES = _RAIZ_REPO / "scripts" / "datos" / "perfil_estandares_res312.json"

SEMILLA_GTC45: tuple[tuple[str, str, object], ...] = (
    (CODIGO_GTC45_ND, "Niveles de deficiencia GTC 45", sorted(ND_VALIDOS, reverse=True)),
    (CODIGO_GTC45_NE, "Niveles de exposición GTC 45", sorted(NE_VALIDOS, reverse=True)),
    (CODIGO_GTC45_NC, "Niveles de consecuencia GTC 45", sorted(NC_VALIDOS, reverse=True)),
    (CODIGO_GTC45_BANDAS_NP, "Bandas de nivel de probabilidad GTC 45", list(BANDAS_NP_SEMILLA)),
    (CODIGO_GTC45_UMBRALES_NR, "Umbrales de nivel de riesgo GTC 45", UMBRALES_NR_SEMILLA),
)


def _leer_json(ruta: Path) -> dict[str, object]:
    payload = json.loads(ruta.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"El archivo {ruta} debe ser un objeto JSON")
    return payload


def construir_pesos_res312() -> dict[str, float]:
    """Mapa numeral → peso a partir del catálogo actual de 60 ítems."""
    datos = _leer_json(_RUTA_ESTANDARES)
    items = datos.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("estandares_minimos_res312.json no tiene ítems")
    pesos: dict[str, float] = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Cada estándar mínimo debe ser un objeto")
        numeral = item.get("numeral")
        peso = item.get("valor_porcentual")
        if not isinstance(numeral, str) or not isinstance(peso, int | float):
            raise ValueError("Cada estándar exige numeral y valor_porcentual")
        pesos[numeral] = float(peso)
    return pesos


def construir_perfiles_res312() -> dict[str, object]:
    """Mapa TABLA_7 / TABLA_21 / TABLA_60 y orden PHVA."""
    return perfiles_para_semilla(_leer_json(_RUTA_PERFILES))


SEMILLA_RES312: tuple[tuple[str, str, object], ...] = (
    (CODIGO_RES312_PESOS, "Pesos de estándares mínimos Res. 0312", construir_pesos_res312()),
    (CODIGO_RES312_PERFILES, "Perfiles de exigibilidad Res. 0312", construir_perfiles_res312()),
    (CODIGO_RES312_UMBRALES, "Umbrales de plan de mejora Res. 0312", UMBRALES_RES312_SEMILLA),
)

SEMILLA_INDICADORES: tuple[tuple[str, str, object], ...] = (
    (
        CODIGO_INDICADORES_FACTOR,
        "Factor de normalización de indicadores SST",
        int(FACTOR_NORMALIZACION_SST),
    ),
    (
        CODIGO_INDICADORES_SENTIDOS,
        "Sentidos de meta de indicadores SST",
        list(SENTIDOS_META_SEMILLA),
    ),
)


async def _sembrar_codigos(
    sesion: AsyncSession,
    semilla: tuple[tuple[str, str, object], ...],
    norma_origen: str,
    vigencia_desde: date,
) -> tuple[int, int]:
    repositorio = RepositorioParametroNormativoSQLAlchemy(sesion)
    creados = 0
    omitidos = 0
    for codigo, nombre, valor in semilla:
        parametro = await repositorio.buscar_por_codigo(codigo)
        if parametro is None:
            parametro = await repositorio.guardar_parametro(
                ParametroNormativo.crear(codigo=codigo, norma_origen=norma_origen, nombre=nombre)
            )
        if parametro.id is None:
            raise RuntimeError(f"El parámetro {codigo} no quedó persistido")
        historial = await repositorio.listar_historial(parametro.id)
        if historial:
            omitidos += 1
            continue
        await repositorio.publicar(
            parametro.id,
            VigenciaParametro.crear(
                parametro_id=parametro.id,
                vigencia_desde=vigencia_desde,
                valor=valor,
            ),
        )
        creados += 1
    return creados, omitidos


async def sembrar_parametricas_gtc45(sesion: AsyncSession) -> tuple[int, int]:
    """Crea parámetros GTC 45 y la vigencia inicial. No pisa una vigencia ya publicada."""
    return await _sembrar_codigos(sesion, SEMILLA_GTC45, "GTC45", VIGENCIA_DESDE_SEMILLA)


async def sembrar_parametricas_res312(sesion: AsyncSession) -> tuple[int, int]:
    """Crea parámetros Res. 0312 y la vigencia inicial. No pisa una vigencia ya publicada."""
    return await _sembrar_codigos(sesion, SEMILLA_RES312, "RES312", VIGENCIA_DESDE_RES312)


async def sembrar_parametricas_indicadores(sesion: AsyncSession) -> tuple[int, int]:
    """Crea parámetros de indicadores y la vigencia inicial. No pisa una vigencia ya publicada."""
    return await _sembrar_codigos(
        sesion, SEMILLA_INDICADORES, "INDICADORES", VIGENCIA_DESDE_INDICADORES
    )
