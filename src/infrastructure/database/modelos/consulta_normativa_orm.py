"""Modelo ORM de `consultas_normativas`."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.database.base import Base


class ConsultaNormativaORM(Base):
    """Pregunta y respuesta de consulta normativa por usuario y empresa."""

    __tablename__ = "consultas_normativas"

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
    pregunta: Mapped[str] = mapped_column(Text(), nullable=False)
    respuesta: Mapped[str] = mapped_column(Text(), nullable=False)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
