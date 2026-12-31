"""Modelo ORM de `periodos_indicador`."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from src.infrastructure.database.base import Base

_MAPA_JSON = JSON().with_variant(JSONB(), "postgresql")


class PeriodoIndicadorORM(Base):
    """Fila de un mes de indicadores de accidentalidad por empresa."""

    __tablename__ = "periodos_indicador"
    __table_args__ = (
        UniqueConstraint("empresa_id", "anio", "mes", name="uq_periodos_indicador_empresa_periodo"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(), primary_key=True, default=uuid4)
    empresa_id: Mapped[UUID] = mapped_column(
        Uuid(),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    anio: Mapped[int] = mapped_column(Integer(), nullable=False)
    mes: Mapped[int] = mapped_column(Integer(), nullable=False)
    numero_accidentes: Mapped[int] = mapped_column(Integer(), nullable=False)
    dias_incapacidad: Mapped[int] = mapped_column(Integer(), nullable=False)
    dias_cargados: Mapped[int] = mapped_column(Integer(), nullable=False)
    horas_trabajadas: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    periodos_transcurridos: Mapped[int] = mapped_column(Integer(), nullable=False)
    periodos_totales: Mapped[int] = mapped_column(Integer(), nullable=False)
    tasa_frecuencia: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    tasa_severidad: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    frecuencia_proyectada: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    severidad_proyectada: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    meta_frecuencia: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    sentido_frecuencia: Mapped[str] = mapped_column(String(20), nullable=False)
    frecuencia_cumplida: Mapped[bool] = mapped_column(nullable=False)
    desviacion_absoluta_frecuencia: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    desviacion_porcentual_frecuencia: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), nullable=True
    )
    meta_severidad: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    sentido_severidad: Mapped[str] = mapped_column(String(20), nullable=False)
    severidad_cumplida: Mapped[bool] = mapped_column(nullable=False)
    desviacion_absoluta_severidad: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    desviacion_porcentual_severidad: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), nullable=True
    )
    vigencias_indicadores: Mapped[dict[str, str] | None] = mapped_column(
        _MAPA_JSON,
        nullable=True,
    )
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    fecha_actualizacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
