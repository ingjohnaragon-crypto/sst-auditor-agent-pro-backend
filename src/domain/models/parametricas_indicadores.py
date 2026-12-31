"""Factor y sentidos de meta de indicadores leídos de la vigencia."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from src.domain.exceptions.parametricas import ValorParametroInvalidoError
from src.domain.services.calculos_estadisticos_sst import FACTOR_NORMALIZACION_SST, SentidoMeta

CODIGO_INDICADORES_FACTOR = "indicadores.factor"
CODIGO_INDICADORES_SENTIDOS = "indicadores.sentidos_meta"
CODIGOS_INDICADORES: tuple[str, ...] = (
    CODIGO_INDICADORES_FACTOR,
    CODIGO_INDICADORES_SENTIDOS,
)
SENTIDOS_META_SEMILLA: tuple[str, ...] = ("MINIMIZAR", "MAXIMIZAR")


@dataclass(frozen=True, slots=True)
class ParametricaIndicadores:
    """Valores vigentes para tasas y comparación de metas."""

    factor: Decimal
    sentidos_meta: frozenset[SentidoMeta]

    @classmethod
    def desde_constantes(cls) -> ParametricaIndicadores:
        """Respaldo cuando no hay fila de paramétrica."""
        return cls(
            factor=FACTOR_NORMALIZACION_SST,
            sentidos_meta=frozenset(SentidoMeta),
        )

    @classmethod
    def desde_valores(cls, valores: dict[str, object]) -> ParametricaIndicadores:
        """Construye la paramétrica desde el JSON de las dos vigencias."""
        factor = _factor_de(valores.get(CODIGO_INDICADORES_FACTOR))
        sentidos = _sentidos_de(valores.get(CODIGO_INDICADORES_SENTIDOS))
        return cls(factor=factor, sentidos_meta=sentidos)


def _factor_de(valor: object) -> Decimal:
    try:
        factor = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValorParametroInvalidoError("indicadores.factor debe ser un número positivo") from exc
    if factor <= 0:
        raise ValorParametroInvalidoError("indicadores.factor debe ser un número positivo")
    return factor


def _sentidos_de(valor: object) -> frozenset[SentidoMeta]:
    if not isinstance(valor, list) or not valor:
        raise ValorParametroInvalidoError("indicadores.sentidos_meta debe ser una lista no vacía")
    sentidos: set[SentidoMeta] = set()
    for item in valor:
        try:
            sentidos.add(SentidoMeta(str(item)))
        except ValueError as exc:
            raise ValorParametroInvalidoError(
                "indicadores.sentidos_meta solo admite MINIMIZAR o MAXIMIZAR"
            ) from exc
    return frozenset(sentidos)
