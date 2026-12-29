"""Cita normativa admitida para sugerencias de controles."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CitaNormativa:
    """Norma, artículo y texto tomados de la referencia SST del repositorio."""

    norma: str
    articulo: str
    texto: str
