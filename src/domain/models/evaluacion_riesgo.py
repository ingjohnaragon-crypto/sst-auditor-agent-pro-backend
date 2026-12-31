"""Entidad de dominio `EvaluacionRiesgo` — GTC 45 Anexo A (NP/NR derivados)."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from src.domain.models.escalas_gtc45 import EscalasGtc45
from src.domain.models.gtc45 import AceptabilidadRiesgo, InterpretacionNR


def interpretar_nr(
    nivel_riesgo: int,
    escalas: EscalasGtc45 | None = None,
) -> InterpretacionNR:
    """Asigna interpretación NR según la vigencia o el respaldo de constantes."""
    vigentes = escalas if escalas is not None else EscalasGtc45.desde_constantes()
    return vigentes.interpretar_nr(nivel_riesgo)


@dataclass
class EvaluacionRiesgo:
    """Evaluación de un peligro con índices derivados (nunca aceptados del cliente)."""

    id: UUID | None
    peligro_id: UUID
    nivel_deficiencia: int
    nivel_exposicion: int
    nivel_consecuencia: int
    nivel_probabilidad: int
    nivel_riesgo: int
    interpretacion_nr: InterpretacionNR
    aceptabilidad: AceptabilidadRiesgo
    vigencias_gtc45: dict[str, UUID] = field(default_factory=dict)
    fecha_creacion: datetime = field(default_factory=lambda: datetime.now(UTC))
    fecha_actualizacion: datetime = field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def crear(
        cls,
        peligro_id: UUID,
        nivel_deficiencia: int,
        nivel_exposicion: int,
        nivel_consecuencia: int,
        escalas: EscalasGtc45 | None = None,
    ) -> "EvaluacionRiesgo":
        """Factoría: valida ND/NE/NC y calcula NP, NR, interpretación y aceptabilidad."""
        vigentes = escalas if escalas is not None else EscalasGtc45.desde_constantes()
        nd, ne, nc = vigentes.validar_nd_ne_nc(
            nivel_deficiencia, nivel_exposicion, nivel_consecuencia
        )
        np = nd * ne
        nr = np * nc
        interpretacion = vigentes.interpretar_nr(nr)
        aceptabilidad = vigentes.aceptabilidad_de(interpretacion)
        return cls(
            id=None,
            peligro_id=peligro_id,
            nivel_deficiencia=nd,
            nivel_exposicion=ne,
            nivel_consecuencia=nc,
            nivel_probabilidad=np,
            nivel_riesgo=nr,
            interpretacion_nr=interpretacion,
            aceptabilidad=aceptabilidad,
        )

    def recalcular(
        self,
        nivel_deficiencia: int,
        nivel_exposicion: int,
        nivel_consecuencia: int,
        escalas: EscalasGtc45 | None = None,
    ) -> None:
        """Reemplaza ND/NE/NC y recalcula derivados (PUT upsert)."""
        vigentes = escalas if escalas is not None else EscalasGtc45.desde_constantes()
        nd, ne, nc = vigentes.validar_nd_ne_nc(
            nivel_deficiencia, nivel_exposicion, nivel_consecuencia
        )
        self.nivel_deficiencia = nd
        self.nivel_exposicion = ne
        self.nivel_consecuencia = nc
        self.nivel_probabilidad = nd * ne
        self.nivel_riesgo = self.nivel_probabilidad * nc
        self.interpretacion_nr = vigentes.interpretar_nr(self.nivel_riesgo)
        self.aceptabilidad = vigentes.aceptabilidad_de(self.interpretacion_nr)
        self.fecha_actualizacion = datetime.now(UTC)
