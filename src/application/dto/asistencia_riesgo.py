"""DTOs de sugerencias de valoración, controles y consulta normativa."""

from pydantic import BaseModel, ConfigDict, Field

from src.application.dto.matriz_riesgo import TipoControlLiteral


class RespuestaSugerenciaValoracion(BaseModel):
    """ND, NE, NC y justificación. No incluye NP ni NR."""

    nivel_deficiencia: int
    nivel_exposicion: int
    nivel_consecuencia: int
    justificacion: str
    requiere_confirmacion: bool = True


class RespuestaControlSugerido(BaseModel):
    tipo: TipoControlLiteral
    descripcion: str


class RespuestaCitaNormativa(BaseModel):
    norma: str
    articulo: str
    texto: str


class RespuestaSugerenciaControles(BaseModel):
    controles: list[RespuestaControlSugerido]
    cita: RespuestaCitaNormativa
    requiere_confirmacion: bool = True


class SolicitudConsultaNormativa(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pregunta: str = Field(min_length=1, max_length=4000)


class RespuestaConsultaNormativa(BaseModel):
    respuesta: str
    aviso: str
