"""Valida el JSON de una vigencia según el código del parámetro."""

from decimal import Decimal

from src.domain.exceptions.parametricas import ValorParametroInvalidoError
from src.domain.models.escalas_gtc45 import (
    BANDAS_NP_SEMILLA,
    CODIGO_GTC45_BANDAS_NP,
    CODIGO_GTC45_NC,
    CODIGO_GTC45_ND,
    CODIGO_GTC45_NE,
    CODIGO_GTC45_UMBRALES_NR,
    UMBRALES_NR_SEMILLA,
    EscalasGtc45,
)
from src.domain.models.gtc45 import NC_VALIDOS, ND_VALIDOS, NE_VALIDOS
from src.domain.models.parametricas_indicadores import (
    CODIGO_INDICADORES_FACTOR,
    CODIGO_INDICADORES_SENTIDOS,
    SENTIDOS_META_SEMILLA,
    ParametricaIndicadores,
)
from src.domain.models.parametricas_res312 import (
    CODIGO_RES312_PERFILES,
    CODIGO_RES312_PESOS,
    CODIGO_RES312_UMBRALES,
    UMBRALES_RES312_SEMILLA,
    ParametricaRes312,
)

_PESOS_TOTAL = Decimal("100")
_PERFILES_MINIMOS: dict[str, object] = {
    "orden_fases_phva": ["PLANEAR"],
    "perfiles": {
        "TABLA_60": {
            "prioridad": 1,
            "regla": {"fallback": True},
            "numerales_no_aplican": [],
        }
    },
}


def validar_valor_parametro(codigo: str, valor: object) -> object:
    """Rechaza un valor que el motor no podría consumir. Devuelve el mismo valor."""
    codigo_limpio = codigo.strip().lower()
    if codigo_limpio in {
        CODIGO_GTC45_ND,
        CODIGO_GTC45_NE,
        CODIGO_GTC45_NC,
        CODIGO_GTC45_BANDAS_NP,
        CODIGO_GTC45_UMBRALES_NR,
    }:
        EscalasGtc45.desde_valores(_escalas_con(codigo_limpio, valor))
        return valor
    if codigo_limpio == CODIGO_RES312_PESOS:
        parametrica = ParametricaRes312.desde_valores(_res312_con(codigo_limpio, valor))
        total = sum(parametrica.pesos.values(), start=Decimal("0"))
        if total != _PESOS_TOTAL:
            raise ValorParametroInvalidoError("res312.pesos debe sumar 100")
        return valor
    if codigo_limpio in {CODIGO_RES312_PERFILES, CODIGO_RES312_UMBRALES}:
        ParametricaRes312.desde_valores(_res312_con(codigo_limpio, valor))
        return valor
    if codigo_limpio in {CODIGO_INDICADORES_FACTOR, CODIGO_INDICADORES_SENTIDOS}:
        ParametricaIndicadores.desde_valores(_indicadores_con(codigo_limpio, valor))
        return valor
    raise ValorParametroInvalidoError(f"No hay validación definida para {codigo_limpio}")


def _escalas_con(codigo: str, valor: object) -> dict[str, object]:
    base: dict[str, object] = {
        CODIGO_GTC45_ND: sorted(ND_VALIDOS),
        CODIGO_GTC45_NE: sorted(NE_VALIDOS),
        CODIGO_GTC45_NC: sorted(NC_VALIDOS),
        CODIGO_GTC45_BANDAS_NP: list(BANDAS_NP_SEMILLA),
        CODIGO_GTC45_UMBRALES_NR: UMBRALES_NR_SEMILLA,
    }
    base[codigo] = valor
    return base


def _res312_con(codigo: str, valor: object) -> dict[str, object]:
    base: dict[str, object] = {
        CODIGO_RES312_PESOS: {"1.1.1": 100},
        CODIGO_RES312_PERFILES: _PERFILES_MINIMOS,
        CODIGO_RES312_UMBRALES: UMBRALES_RES312_SEMILLA,
    }
    base[codigo] = valor
    return base


def _indicadores_con(codigo: str, valor: object) -> dict[str, object]:
    base: dict[str, object] = {
        CODIGO_INDICADORES_FACTOR: 240000,
        CODIGO_INDICADORES_SENTIDOS: list(SENTIDOS_META_SEMILLA),
    }
    base[codigo] = valor
    return base
