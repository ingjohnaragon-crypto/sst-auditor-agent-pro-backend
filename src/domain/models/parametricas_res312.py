"""Pesos, perfiles y umbrales de la Resolución 0312 leídos de la vigencia."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from src.domain.exceptions.parametricas import ValorParametroInvalidoError
from src.domain.models.autoevaluacion import UMBRAL_PLAN_MEJORA
from src.domain.models.estandar_minimo import EstandarMinimo
from src.domain.models.perfil_estandares import MapaPerfilEstandares

CODIGO_RES312_PESOS = "res312.pesos"
CODIGO_RES312_PERFILES = "res312.perfiles"
CODIGO_RES312_UMBRALES = "res312.umbrales"
CODIGOS_RES312: tuple[str, ...] = (
    CODIGO_RES312_PESOS,
    CODIGO_RES312_PERFILES,
    CODIGO_RES312_UMBRALES,
)

UMBRALES_RES312_SEMILLA: dict[str, object] = {
    "critico_menor_que": 60,
    "moderadamente_aceptable_desde": 60,
    "moderadamente_aceptable_hasta": 85,
    "aceptable_mayor_que": 85,
    "umbral_plan_mejora": 85,
}


@dataclass(frozen=True, slots=True)
class ParametricaRes312:
    """Valores vigentes para calificar y decidir el plan de mejora."""

    pesos: dict[str, Decimal]
    mapa_perfil: MapaPerfilEstandares
    umbral_plan_mejora: Decimal
    critico_menor_que: Decimal
    moderadamente_aceptable_desde: Decimal
    moderadamente_aceptable_hasta: Decimal
    aceptable_mayor_que: Decimal

    @classmethod
    def desde_respaldo(cls, mapa_perfil: MapaPerfilEstandares) -> ParametricaRes312:
        """Respaldo: pesos del catálogo, mapa JSON y umbral 85."""
        return cls(
            pesos={},
            mapa_perfil=mapa_perfil,
            umbral_plan_mejora=UMBRAL_PLAN_MEJORA,
            critico_menor_que=Decimal("60"),
            moderadamente_aceptable_desde=Decimal("60"),
            moderadamente_aceptable_hasta=Decimal("85"),
            aceptable_mayor_que=Decimal("85"),
        )

    @classmethod
    def desde_valores(cls, valores: dict[str, object]) -> ParametricaRes312:
        """Construye la paramétrica a partir de los JSON de vigencia."""
        pesos = _pesos(valores.get(CODIGO_RES312_PESOS))
        mapa = _perfiles(valores.get(CODIGO_RES312_PERFILES))
        umbrales = _umbrales(valores.get(CODIGO_RES312_UMBRALES))
        return cls(
            pesos=pesos,
            mapa_perfil=mapa,
            umbral_plan_mejora=umbrales["umbral_plan_mejora"],
            critico_menor_que=umbrales["critico_menor_que"],
            moderadamente_aceptable_desde=umbrales["moderadamente_aceptable_desde"],
            moderadamente_aceptable_hasta=umbrales["moderadamente_aceptable_hasta"],
            aceptable_mayor_que=umbrales["aceptable_mayor_que"],
        )

    def peso_de(self, estandar: EstandarMinimo) -> Decimal:
        """Peso de la vigencia; si el numeral no está, usa el catálogo."""
        return self.pesos.get(estandar.numeral, estandar.valor_porcentual)


def _a_decimal(valor: object, codigo: str) -> Decimal:
    if isinstance(valor, bool) or not isinstance(valor, int | float | str | Decimal):
        raise ValorParametroInvalidoError(f"{codigo} exige un número")
    try:
        return Decimal(str(valor))
    except (InvalidOperation, ValueError) as exc:
        raise ValorParametroInvalidoError(f"{codigo} exige un número") from exc


def _pesos(valor: object) -> dict[str, Decimal]:
    if not isinstance(valor, dict) or not valor:
        raise ValorParametroInvalidoError("res312.pesos debe ser un objeto no vacío")
    pesos: dict[str, Decimal] = {}
    for numeral, peso in valor.items():
        if not isinstance(numeral, str) or not numeral.strip():
            raise ValorParametroInvalidoError("res312.pesos exige numerales no vacíos")
        pesos[numeral.strip()] = _a_decimal(peso, "res312.pesos")
    return pesos


def _perfiles(valor: object) -> MapaPerfilEstandares:
    if not isinstance(valor, dict):
        raise ValorParametroInvalidoError("res312.perfiles debe ser un objeto")
    try:
        return MapaPerfilEstandares.desde_dict(valor)
    except ValueError as exc:
        raise ValorParametroInvalidoError(str(exc)) from exc


def _umbrales(valor: object) -> dict[str, Decimal]:
    if not isinstance(valor, dict):
        raise ValorParametroInvalidoError("res312.umbrales debe ser un objeto")
    claves = (
        "critico_menor_que",
        "moderadamente_aceptable_desde",
        "moderadamente_aceptable_hasta",
        "aceptable_mayor_que",
        "umbral_plan_mejora",
    )
    resultado: dict[str, Decimal] = {}
    for clave in claves:
        if clave not in valor:
            raise ValorParametroInvalidoError(f"res312.umbrales exige {clave}")
        resultado[clave] = _a_decimal(valor[clave], f"res312.umbrales.{clave}")
    return resultado


def perfiles_para_semilla(datos: dict[str, Any]) -> dict[str, Any]:
    """Extrae el mapa que consume `MapaPerfilEstandares`."""
    return {
        "perfiles": datos["perfiles"],
        "orden_fases_phva": datos["orden_fases_phva"],
    }
