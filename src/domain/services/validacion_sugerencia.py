"""Validación de sugerencias del modelo contra la paramétrica GTC 45 y las citas."""

from __future__ import annotations

import json
import re
from typing import Any

from src.domain.exceptions.asistencia_riesgo import SugerenciaInvalidaError
from src.domain.models.cita_normativa import CitaNormativa
from src.domain.models.gtc45 import (
    NC_VALIDOS,
    ND_VALIDOS,
    NE_VALIDOS,
    ClasificacionPeligro,
    TipoControl,
)

NORMA_DECRETO_1072 = "Decreto 1072 de 2015"
NORMA_RESOLUCION_312 = "Resolución 312 de 2019"

# Artículos listados en `.sst-agent-document.md`. Cadena vacía = cita genérica
# del Decreto 1072 cuando la categoría no tiene norma específica.
ARTICULOS_DECRETO_1072: frozenset[str] = frozenset(
    {
        "",
        "2.2.4.2.1.1",
        "2.2.4.6.13",
        "2.2.4.6.24",
        "2.2.4.6.28",
        "2.2.1.5.8",
    }
)

CITA_DECRETO_1072_POR_DEFECTO = CitaNormativa(
    norma=NORMA_DECRETO_1072,
    articulo="",
    texto=(
        "El Decreto 1072 de 2015 exige identificar peligros, evaluar y valorar "
        "los riesgos y determinar controles."
    ),
)

_ALIAS_NORMA: dict[str, str] = {
    "decreto 1072 de 2015": NORMA_DECRETO_1072,
    "decreto 1072": NORMA_DECRETO_1072,
    "d. 1072 de 2015": NORMA_DECRETO_1072,
    "d. 1072": NORMA_DECRETO_1072,
    "d 1072": NORMA_DECRETO_1072,
    "resolución 312 de 2019": NORMA_RESOLUCION_312,
    "resolucion 312 de 2019": NORMA_RESOLUCION_312,
    "res. 312 de 2019": NORMA_RESOLUCION_312,
    "res. 312": NORMA_RESOLUCION_312,
    "resolución 0312 de 2019": NORMA_RESOLUCION_312,
    "resolucion 0312 de 2019": NORMA_RESOLUCION_312,
}

# Ninguna clasificación de peligro tiene norma específica en la tabla de reglas.
_NORMA_POR_CLASIFICACION: dict[ClasificacionPeligro, CitaNormativa] = {}


def extraer_objeto_json(texto: str) -> dict[str, Any]:
    """Parsea un objeto JSON, admitiendo cercas markdown."""
    limpio = texto.strip()
    if limpio.startswith("```"):
        limpio = re.sub(r"^```(?:json)?\s*", "", limpio, flags=re.IGNORECASE)
        limpio = re.sub(r"\s*```$", "", limpio)
    try:
        dato = json.loads(limpio)
    except json.JSONDecodeError as exc:
        raise SugerenciaInvalidaError("La respuesta del modelo no es JSON válido") from exc
    if not isinstance(dato, dict):
        raise SugerenciaInvalidaError("La respuesta del modelo debe ser un objeto JSON")
    return dato


def _a_entero(valor: object) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int | str):
        raise TypeError("valor no entero")
    return int(valor)


def validar_nd_ne_nc(
    nivel_deficiencia: object,
    nivel_exposicion: object,
    nivel_consecuencia: object,
) -> tuple[int, int, int]:
    """Rechaza ND, NE o NC fuera de los conjuntos vigentes."""
    try:
        nd = _a_entero(nivel_deficiencia)
        ne = _a_entero(nivel_exposicion)
        nc = _a_entero(nivel_consecuencia)
    except (TypeError, ValueError) as exc:
        raise SugerenciaInvalidaError("ND, NE y NC deben ser enteros de la paramétrica") from exc
    if nd not in ND_VALIDOS:
        raise SugerenciaInvalidaError(
            f"Nivel de deficiencia inválido: {nd}; debe ser uno de {sorted(ND_VALIDOS)}"
        )
    if ne not in NE_VALIDOS:
        raise SugerenciaInvalidaError(
            f"Nivel de exposición inválido: {ne}; debe ser uno de {sorted(NE_VALIDOS)}"
        )
    if nc not in NC_VALIDOS:
        raise SugerenciaInvalidaError(
            f"Nivel de consecuencia inválido: {nc}; debe ser uno de {sorted(NC_VALIDOS)}"
        )
    return nd, ne, nc


def validar_tipo_control(tipo: object) -> TipoControl:
    """Rechaza un tipo de control fuera de la jerarquía."""
    try:
        return TipoControl(str(tipo).strip().upper())
    except ValueError as exc:
        raise SugerenciaInvalidaError(f"Tipo de control inválido: {tipo}") from exc


def cita_por_clasificacion(clasificacion: ClasificacionPeligro) -> CitaNormativa:
    """Si la categoría no tiene norma específica, usa el Decreto 1072."""
    return _NORMA_POR_CLASIFICACION.get(clasificacion, CITA_DECRETO_1072_POR_DEFECTO)


def _normalizar_norma(norma: str) -> str:
    clave = " ".join(norma.strip().lower().split())
    if clave not in _ALIAS_NORMA:
        raise SugerenciaInvalidaError(f"Norma no admitida: {norma}")
    return _ALIAS_NORMA[clave]


def validar_cita(norma: object, articulo: object, texto: object) -> CitaNormativa:
    """Acepta solo normas y artículos de la referencia SST del repositorio."""
    if not isinstance(norma, str) or not norma.strip():
        raise SugerenciaInvalidaError("La cita debe incluir una norma")
    norma_ok = _normalizar_norma(norma)
    articulo_txt = "" if articulo is None else str(articulo).strip()
    if norma_ok == NORMA_DECRETO_1072 and articulo_txt not in ARTICULOS_DECRETO_1072:
        raise SugerenciaInvalidaError(f"Artículo no admitido para el Decreto 1072: {articulo_txt}")
    if norma_ok == NORMA_RESOLUCION_312 and articulo_txt not in {"", "312", "0312"}:
        raise SugerenciaInvalidaError(
            f"Artículo no admitido para la Resolución 312: {articulo_txt}"
        )
    texto_txt = "" if texto is None else str(texto).strip()
    if not texto_txt:
        texto_txt = cita_por_clasificacion(ClasificacionPeligro.FISICO).texto
    return CitaNormativa(norma=norma_ok, articulo=articulo_txt, texto=texto_txt)


def validar_sugerencia_valoracion(payload: dict[str, Any]) -> tuple[int, int, int, str]:
    """Valida ND/NE/NC y exige justificación no vacía. No calcula NP ni NR."""
    nd, ne, nc = validar_nd_ne_nc(
        payload.get("nivel_deficiencia"),
        payload.get("nivel_exposicion"),
        payload.get("nivel_consecuencia"),
    )
    justificacion = str(payload.get("justificacion") or "").strip()
    if not justificacion:
        raise SugerenciaInvalidaError("La justificación de la sugerencia no puede estar vacía")
    return nd, ne, nc, justificacion


def validar_sugerencia_controles(
    payload: dict[str, Any],
    clasificacion: ClasificacionPeligro,
) -> tuple[list[tuple[TipoControl, str]], CitaNormativa]:
    """Valida tipos de control y cita; completa la cita por defecto si falta."""
    crudos = payload.get("controles")
    if not isinstance(crudos, list) or not crudos:
        raise SugerenciaInvalidaError("La sugerencia debe incluir al menos un control")
    controles: list[tuple[TipoControl, str]] = []
    for item in crudos:
        if not isinstance(item, dict):
            raise SugerenciaInvalidaError("Cada control sugerido debe ser un objeto")
        tipo = validar_tipo_control(item.get("tipo"))
        descripcion = str(item.get("descripcion") or "").strip()
        if not descripcion:
            raise SugerenciaInvalidaError("La descripción del control no puede estar vacía")
        controles.append((tipo, descripcion))

    cita_cruda = payload.get("cita")
    if cita_cruda is None:
        cita = cita_por_clasificacion(clasificacion)
    elif not isinstance(cita_cruda, dict):
        raise SugerenciaInvalidaError("La cita normativa debe ser un objeto")
    else:
        cita = validar_cita(
            cita_cruda.get("norma"),
            cita_cruda.get("articulo"),
            cita_cruda.get("texto"),
        )
    return controles, cita
