"""Modelos ORM de parámetros normativos y sus vigencias."""

from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    false,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from src.infrastructure.database.base import Base

_VALOR_JSON = JSON().with_variant(JSONB(), "postgresql")


class ParametroNormativoORM(Base):
    """Fila de la tabla `parametros_normativos`."""

    __tablename__ = "parametros_normativos"

    id: Mapped[UUID] = mapped_column(Uuid(), primary_key=True, default=uuid4)
    codigo: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    norma_origen: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    fecha_actualizacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class VigenciaParametroORM(Base):
    """Fila de la tabla `vigencias_parametro`."""

    __tablename__ = "vigencias_parametro"
    __table_args__ = (
        UniqueConstraint(
            "parametro_id",
            "vigencia_desde",
            name="uq_vigencias_parametro_desde",
        ),
        CheckConstraint(
            "vigencia_hasta IS NULL OR vigencia_hasta >= vigencia_desde",
            name="ck_vigencias_parametro_intervalo",
        ),
        Index(
            "uq_vigencias_parametro_abierta",
            "parametro_id",
            unique=True,
            sqlite_where=text("vigencia_hasta IS NULL"),
            postgresql_where=text("vigencia_hasta IS NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(), primary_key=True, default=uuid4)
    parametro_id: Mapped[UUID] = mapped_column(
        Uuid(),
        ForeignKey("parametros_normativos.id"),
        nullable=False,
        index=True,
    )
    vigencia_desde: Mapped[date] = mapped_column(Date(), nullable=False)
    vigencia_hasta: Mapped[date | None] = mapped_column(Date(), nullable=True)
    valor: Mapped[object] = mapped_column(_VALOR_JSON, nullable=False)
    publicada_por: Mapped[UUID | None] = mapped_column(
        Uuid(), ForeignKey("usuarios.id"), nullable=True
    )
    publicada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    usada: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=false(), default=False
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
