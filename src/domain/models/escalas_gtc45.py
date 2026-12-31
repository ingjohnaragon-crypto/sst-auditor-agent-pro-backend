"""Escalas GTC 45 leídas de la vigencia o del respaldo de constantes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.domain.exceptions.matriz_riesgo import ValorGtcInvalidoError
from src.domain.exceptions.parametricas import ValorParametroInvalidoError
from src.domain.models.gtc45 import (
    NC_VALIDOS,
    ND_VALIDOS,
    NE_VALIDOS,
    AceptabilidadRiesgo,
    InterpretacionNR,
)

CODIGO_GTC45_ND = "gtc45.nd"
CODIGO_GTC45_NE = "gtc45.ne"
CODIGO_GTC45_NC = "gtc45.nc"
CODIGO_GTC45_BANDAS_NP = "gtc45.bandas_np"
CODIGO_GTC45_UMBRALES_NR = "gtc45.umbrales_nr"
CODIGOS_GTC45: tuple[str, ...] = (
    CODIGO_GTC45_ND,
    CODIGO_GTC45_NE,
    CODIGO_GTC45_NC,
    CODIGO_GTC45_BANDAS_NP,
    CODIGO_GTC45_UMBRALES_NR,
)

BANDAS_NP_SEMILLA: tuple[dict[str, int | str], ...] = (
    {"codigo": "MUY_ALTO", "minimo": 24, "maximo": 40},
    {"codigo": "ALTO", "minimo": 10, "maximo": 20},
    {"codigo": "MEDIO", "minimo": 6, "maximo": 8},
    {"codigo": "BAJO", "minimo": 0, "maximo": 4},
)

UMBRALES_NR_SEMILLA: dict[str, object] = {
    "rangos": [
        {"interpretacion": "I", "minimo": 600, "maximo": 4000},
        {"interpretacion": "II", "minimo": 150, "maximo": 500},
        {"interpretacion": "III", "minimo": 40, "maximo": 120},
        {"interpretacion": "IV", "minimo": 0, "maximo": 20},
    ],
    "aceptabilidad": {
        "I": "NO_ACEPTABLE",
        "II": "ACEPTABLE_CON_CONTROL",
        "III": "MEJORABLE",
        "IV": "ACEPTABLE",
    },
}


@dataclass(frozen=True, slots=True)
class RangoEntero:
    """Intervalo cerrado de un índice GTC 45."""

    minimo: int
    maximo: int

    def contiene(self, valor: int) -> bool:
        return self.minimo <= valor <= self.maximo


@dataclass(frozen=True, slots=True)
class EscalasGtc45:
    """Conjuntos y umbrales vigentes para validar y calcular una evaluación."""

    nd: frozenset[int]
    ne: frozenset[int]
    nc: frozenset[int]
    bandas_np: tuple[tuple[str, RangoEntero], ...]
    rangos_nr: tuple[tuple[InterpretacionNR, RangoEntero], ...]
    aceptabilidad: dict[InterpretacionNR, AceptabilidadRiesgo]

    @classmethod
    def desde_constantes(cls) -> EscalasGtc45:
        """Respaldo con los valores actuales del código, incluida la decisión D1."""
        return cls.desde_valores(
            {
                CODIGO_GTC45_ND: sorted(ND_VALIDOS),
                CODIGO_GTC45_NE: sorted(NE_VALIDOS),
                CODIGO_GTC45_NC: sorted(NC_VALIDOS),
                CODIGO_GTC45_BANDAS_NP: list(BANDAS_NP_SEMILLA),
                CODIGO_GTC45_UMBRALES_NR: UMBRALES_NR_SEMILLA,
            }
        )

    @classmethod
    def desde_valores(cls, valores: dict[str, object]) -> EscalasGtc45:
        """Construye las escalas a partir de los JSON de vigencia."""
        nd = _conjunto_enteros(valores.get(CODIGO_GTC45_ND), CODIGO_GTC45_ND)
        ne = _conjunto_enteros(valores.get(CODIGO_GTC45_NE), CODIGO_GTC45_NE)
        nc = _conjunto_enteros(valores.get(CODIGO_GTC45_NC), CODIGO_GTC45_NC)
        bandas = _bandas_np(valores.get(CODIGO_GTC45_BANDAS_NP))
        rangos, aceptabilidad = _umbrales_nr(valores.get(CODIGO_GTC45_UMBRALES_NR))
        return cls(
            nd=nd,
            ne=ne,
            nc=nc,
            bandas_np=bandas,
            rangos_nr=rangos,
            aceptabilidad=aceptabilidad,
        )

    def validar_nd_ne_nc(self, nd: int, ne: int, nc: int) -> tuple[int, int, int]:
        if nd not in self.nd:
            raise ValorGtcInvalidoError(
                f"Nivel de deficiencia inválido: {nd}; debe ser uno de {sorted(self.nd)}"
            )
        if ne not in self.ne:
            raise ValorGtcInvalidoError(
                f"Nivel de exposición inválido: {ne}; debe ser uno de {sorted(self.ne)}"
            )
        if nc not in self.nc:
            raise ValorGtcInvalidoError(
                f"Nivel de consecuencia inválido: {nc}; debe ser uno de {sorted(self.nc)}"
            )
        return nd, ne, nc

    def interpretar_nr(self, nivel_riesgo: int) -> InterpretacionNR:
        for interpretacion, rango in self.rangos_nr:
            if rango.contiene(nivel_riesgo):
                return interpretacion
        raise ValorGtcInvalidoError(
            f"Nivel de riesgo {nivel_riesgo} no encaja en los rangos de la tabla A.3"
        )

    def aceptabilidad_de(self, interpretacion: InterpretacionNR) -> AceptabilidadRiesgo:
        try:
            return self.aceptabilidad[interpretacion]
        except KeyError as exc:
            raise ValorGtcInvalidoError(
                f"No hay aceptabilidad definida para la interpretación {interpretacion}"
            ) from exc


def _conjunto_enteros(valor: object, codigo: str) -> frozenset[int]:
    if not isinstance(valor, list) or not valor:
        raise ValorParametroInvalidoError(f"{codigo} debe ser una lista no vacía de enteros")
    enteros: list[int] = []
    for item in valor:
        if isinstance(item, bool) or not isinstance(item, int):
            raise ValorParametroInvalidoError(f"{codigo} solo admite enteros")
        enteros.append(item)
    return frozenset(enteros)


def _bandas_np(valor: object) -> tuple[tuple[str, RangoEntero], ...]:
    if not isinstance(valor, list) or not valor:
        raise ValorParametroInvalidoError("gtc45.bandas_np debe ser una lista no vacía")
    bandas: list[tuple[str, RangoEntero]] = []
    for item in valor:
        if not isinstance(item, dict):
            raise ValorParametroInvalidoError("Cada banda de NP debe ser un objeto")
        codigo = item.get("codigo")
        if not isinstance(codigo, str) or not codigo.strip():
            raise ValorParametroInvalidoError("Cada banda de NP exige un código")
        bandas.append((codigo.strip(), _rango(item, "gtc45.bandas_np")))
    return tuple(bandas)


def _umbrales_nr(
    valor: object,
) -> tuple[
    tuple[tuple[InterpretacionNR, RangoEntero], ...],
    dict[InterpretacionNR, AceptabilidadRiesgo],
]:
    if not isinstance(valor, dict):
        raise ValorParametroInvalidoError("gtc45.umbrales_nr debe ser un objeto")
    rangos_crudos = valor.get("rangos")
    mapa_crudo = valor.get("aceptabilidad")
    if not isinstance(rangos_crudos, list) or not rangos_crudos:
        raise ValorParametroInvalidoError("gtc45.umbrales_nr.rangos debe ser una lista no vacía")
    if not isinstance(mapa_crudo, dict) or not mapa_crudo:
        raise ValorParametroInvalidoError("gtc45.umbrales_nr.aceptabilidad debe ser un objeto")
    rangos: list[tuple[InterpretacionNR, RangoEntero]] = []
    for item in rangos_crudos:
        if not isinstance(item, dict):
            raise ValorParametroInvalidoError("Cada rango de NR debe ser un objeto")
        etiqueta = item.get("interpretacion")
        try:
            interpretacion = InterpretacionNR(str(etiqueta))
        except ValueError as exc:
            raise ValorParametroInvalidoError(f"Interpretación NR inválida: {etiqueta}") from exc
        rangos.append((interpretacion, _rango(item, "gtc45.umbrales_nr")))
    aceptabilidad: dict[InterpretacionNR, AceptabilidadRiesgo] = {}
    for clave, codigo in mapa_crudo.items():
        try:
            aceptabilidad[InterpretacionNR(str(clave))] = AceptabilidadRiesgo(str(codigo))
        except ValueError as exc:
            raise ValorParametroInvalidoError(
                f"Aceptabilidad inválida para {clave}: {codigo}"
            ) from exc
    return tuple(rangos), aceptabilidad


def _rango(item: dict[str, Any], codigo: str) -> RangoEntero:
    minimo = item.get("minimo")
    maximo = item.get("maximo")
    if isinstance(minimo, bool) or isinstance(maximo, bool):
        raise ValorParametroInvalidoError(f"{codigo} exige mínimo y máximo enteros")
    if not isinstance(minimo, int) or not isinstance(maximo, int):
        raise ValorParametroInvalidoError(f"{codigo} exige mínimo y máximo enteros")
    if maximo < minimo:
        raise ValorParametroInvalidoError(f"{codigo} tiene un rango invertido")
    return RangoEntero(minimo=minimo, maximo=maximo)
