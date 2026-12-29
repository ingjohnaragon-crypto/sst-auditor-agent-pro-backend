"""Modelo ORM de `solicitudes_sugerencia`."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.database.base import Base


class SolicitudSugerenciaORM(Base):
    """Auditoría de una sugerencia. No guarda prompt, clave ni cuerpo del proveedor."""

    __tablename__ = "solicitudes_sugerencia"

    id: Mapped[UUID] = mapped_column(Uuid(), primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(
        Uuid(), ForeignKey("usuarios.id"), nullable=False, index=True
    )
    empresa_id: Mapped[UUID] = mapped_column(
        Uuid(),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    peligro_id: Mapped[UUID | None] = mapped_column(
        Uuid(), ForeignKey("peligros.id", ondelete="SET NULL"), nullable=True
    )
    evaluacion_id: Mapped[UUID | None] = mapped_column(
        Uuid(),
        ForeignKey("evaluaciones_riesgo.id", ondelete="SET NULL"),
        nullable=True,
    )
    tipo: Mapped[str] = mapped_column(String(20), nullable=False)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
