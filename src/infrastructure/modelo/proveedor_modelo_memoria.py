"""Doble en memoria del proveedor de modelo — sin red ni clave real."""

from src.domain.ports.proveedor_modelo import ProveedorModelo

RESPUESTA_VALORACION_VALIDA = (
    '{"nivel_deficiencia": 6, "nivel_exposicion": 3, "nivel_consecuencia": 25, '
    '"justificacion": "Deficiencia alta por exposición frecuente a ruido."}'
)
RESPUESTA_CONTROLES_VALIDA = (
    '{"controles": [{"tipo": "INGENIERIA", "descripcion": "Encerramiento acústico"}], '
    '"cita": {"norma": "Decreto 1072 de 2015", "articulo": "", '
    '"texto": "El Decreto 1072 de 2015 exige determinar controles."}}'
)
RESPUESTA_CONSULTA_VALIDA = (
    '{"respuesta": "El Decreto 1072 de 2015 exige identificar peligros y valorar riesgos."}'
)


class ProveedorModeloMemoria(ProveedorModelo):
    """Devuelve JSON fijo según el tipo de instrucción."""

    def __init__(self, respuesta: str | None = None) -> None:
        self.respuesta = respuesta
        self.llamadas: list[tuple[str, str]] = []

    async def completar(self, instruccion: str, contexto: str) -> str:
        self.llamadas.append((instruccion, contexto))
        if self.respuesta is not None:
            return self.respuesta
        texto = instruccion.lower()
        if "controles" in texto:
            return RESPUESTA_CONTROLES_VALIDA
        if "consulta" in texto:
            return RESPUESTA_CONSULTA_VALIDA
        return RESPUESTA_VALORACION_VALIDA
