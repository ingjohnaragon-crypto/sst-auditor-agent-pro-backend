"""Instrucciones del modelo para sugerencias y consulta normativa."""

from src.domain.models.escalas_gtc45 import EscalasGtc45

INSTRUCCION_VALORACION = (
    "Eres un asistente de SST. Sugiere ND, NE y NC de la GTC 45 para el peligro "
    "descrito. ND solo puede ser 10, 6, 2 o 0. NE solo 4, 3, 2 o 1. NC solo "
    "100, 60, 25 o 10. No calcules NP ni NR. Responde únicamente un objeto JSON "
    "con las claves nivel_deficiencia, nivel_exposicion, nivel_consecuencia y "
    "justificacion. Tipo de solicitud: valoracion."
)


def instruccion_valoracion(escalas: EscalasGtc45) -> str:
    """Arma la instrucción con los conjuntos de la vigencia activa."""
    nd = ", ".join(str(valor) for valor in sorted(escalas.nd, reverse=True))
    ne = ", ".join(str(valor) for valor in sorted(escalas.ne, reverse=True))
    nc = ", ".join(str(valor) for valor in sorted(escalas.nc, reverse=True))
    return (
        "Eres un asistente de SST. Sugiere ND, NE y NC de la GTC 45 para el peligro "
        f"descrito. ND solo puede ser {nd}. NE solo {ne}. NC solo {nc}. "
        "No calcules NP ni NR. Responde únicamente un objeto JSON "
        "con las claves nivel_deficiencia, nivel_exposicion, nivel_consecuencia y "
        "justificacion. Tipo de solicitud: valoracion."
    )


INSTRUCCION_CONTROLES = (
    "Eres un asistente de SST. Propón controles según la jerarquía: ELIMINACION, "
    "SUSTITUCION, INGENIERIA, ADMINISTRATIVO, EPP. Incluye una cita normativa "
    "solo de esta lista: Decreto 1072 de 2015 (artículos 2.2.4.2.1.1, 2.2.4.6.13, "
    "2.2.4.6.24, 2.2.4.6.28, 2.2.1.5.8 o artículo vacío) o Resolución 312 de 2019. "
    "Si la categoría no tiene norma específica, cita el Decreto 1072 de 2015. "
    "Responde únicamente un objeto JSON con las claves controles (lista de "
    "{tipo, descripcion}) y cita ({norma, articulo, texto}). Tipo de solicitud: controles."
)

INSTRUCCION_CONSULTA = (
    "Eres un asistente de consulta normativa de SST en Colombia. Responde solo "
    "sobre el Decreto 1072 de 2015 y la Resolución 0312 de 2019. No estimes multas. "
    "No reemplaces la calificación ni la valoración del riesgo. "
    "Redacta en español con ortografía correcta, conservando tildes y la letra ñ. "
    "Empieza con un párrafo breve que responda la pregunta. Si enumeras varios puntos, "
    "escribe como máximo seis, cada uno en su propia línea y comenzando con '1. ', '2. ', "
    "etc. Separa los párrafos con una línea en blanco. No uses títulos, tablas ni negritas. "
    "Responde únicamente un objeto JSON con la clave respuesta, cuyo valor sea una sola "
    "cadena de texto. No lo envuelvas en bloques de código. Tipo de solicitud: consulta."
)
