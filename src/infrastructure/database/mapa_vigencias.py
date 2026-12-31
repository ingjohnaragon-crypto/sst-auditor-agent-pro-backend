"""Serialización del mapa JSONB `{codigo: vigencia_id}`."""

from uuid import UUID


def mapa_a_json(mapa: dict[str, UUID] | None) -> dict[str, str]:
    """Convierte el mapa de dominio a JSON persistible."""
    if not mapa:
        return {}
    return {codigo: str(vigencia_id) for codigo, vigencia_id in mapa.items()}


def mapa_desde_json(valor: object) -> dict[str, UUID]:
    """Reconstruye el mapa de dominio desde JSONB o un dict vacío."""
    if not isinstance(valor, dict):
        return {}
    mapa: dict[str, UUID] = {}
    for codigo, vigencia_id in valor.items():
        mapa[str(codigo)] = UUID(str(vigencia_id))
    return mapa
