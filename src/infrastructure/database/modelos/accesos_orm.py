"""Modelos ORM de funcionalidades, permisos, perfiles y tablas puente."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.database.base import Base


class FuncionalidadORM(Base):
    """Fila de la tabla `funcionalidades`."""

    __tablename__ = "funcionalidades"

    id: Mapped[UUID] = mapped_column(Uuid(), primary_key=True, default=uuid4)
    codigo: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    orden: Mapped[int] = mapped_column(Integer(), nullable=False)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    fecha_actualizacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class PermisoORM(Base):
    """Fila de la tabla `permisos`."""

    __tablename__ = "permisos"
    __table_args__ = (
        UniqueConstraint("funcionalidad_id", "accion", name="uq_permisos_funcionalidad_accion"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(), primary_key=True, default=uuid4)
    funcionalidad_id: Mapped[UUID] = mapped_column(
        Uuid(), ForeignKey("funcionalidades.id"), nullable=False
    )
    accion: Mapped[str] = mapped_column(String(30), nullable=False)
    codigo: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    reservado: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    fecha_actualizacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class PerfilORM(Base):
    """Fila de la tabla `perfiles`."""

    __tablename__ = "perfiles"
    __table_args__ = (Index("uq_perfiles_nombre_lower", text("lower(nombre)"), unique=True),)

    id: Mapped[UUID] = mapped_column(Uuid(), primary_key=True, default=uuid4)
    codigo: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(String(300), nullable=True)
    es_sistema: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    fecha_actualizacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class PerfilPermisoORM(Base):
    """Puente `perfil_permisos`. El perfil borra en cascada sus vínculos."""

    __tablename__ = "perfil_permisos"

    perfil_id: Mapped[UUID] = mapped_column(
        Uuid(),
        ForeignKey("perfiles.id", ondelete="CASCADE"),
        primary_key=True,
    )
    permiso_id: Mapped[UUID] = mapped_column(
        Uuid(),
        ForeignKey("permisos.id"),
        primary_key=True,
    )


class UsuarioPerfilORM(Base):
    """Puente `usuario_perfiles`. Sin cascada: los usuarios no se borran."""

    __tablename__ = "usuario_perfiles"
    __table_args__ = (Index("ix_usuario_perfiles_perfil_id", "perfil_id"),)

    usuario_id: Mapped[UUID] = mapped_column(
        Uuid(),
        ForeignKey("usuarios.id"),
        primary_key=True,
    )
    perfil_id: Mapped[UUID] = mapped_column(
        Uuid(),
        ForeignKey("perfiles.id"),
        primary_key=True,
    )
