"""Crea tablas de funcionalidades, permisos, perfiles y hace opcional `usuarios.rol`.

Revision ID: a3b4c5d6e7f8
Revises: f2a3b4c5d6e7
Create Date: 2026-12-30

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a3b4c5d6e7f8"
down_revision: str | None = "f2a3b4c5d6e7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "funcionalidades",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("codigo", sa.String(length=80), nullable=False),
        sa.Column("nombre", sa.String(length=150), nullable=False),
        sa.Column("orden", sa.Integer(), nullable=False),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "fecha_actualizacion",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("codigo"),
    )
    op.create_table(
        "permisos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("funcionalidad_id", sa.Uuid(), nullable=False),
        sa.Column("accion", sa.String(length=30), nullable=False),
        sa.Column("codigo", sa.String(length=120), nullable=False),
        sa.Column("reservado", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "fecha_actualizacion",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["funcionalidad_id"], ["funcionalidades.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("codigo"),
        sa.UniqueConstraint("funcionalidad_id", "accion", name="uq_permisos_funcionalidad_accion"),
    )
    op.create_table(
        "perfiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("codigo", sa.String(length=80), nullable=False),
        sa.Column("nombre", sa.String(length=150), nullable=False),
        sa.Column("descripcion", sa.String(length=300), nullable=True),
        sa.Column("es_sistema", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "fecha_actualizacion",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("codigo"),
    )
    op.create_index(
        "uq_perfiles_nombre_lower",
        "perfiles",
        [sa.text("lower(nombre)")],
        unique=True,
    )
    op.create_table(
        "perfil_permisos",
        sa.Column("perfil_id", sa.Uuid(), nullable=False),
        sa.Column("permiso_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["perfil_id"], ["perfiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["permiso_id"], ["permisos.id"]),
        sa.PrimaryKeyConstraint("perfil_id", "permiso_id"),
    )
    op.create_table(
        "usuario_perfiles",
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("perfil_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"]),
        sa.ForeignKeyConstraint(["perfil_id"], ["perfiles.id"]),
        sa.PrimaryKeyConstraint("usuario_id", "perfil_id"),
    )
    op.create_index("ix_usuario_perfiles_perfil_id", "usuario_perfiles", ["perfil_id"])
    op.alter_column("usuarios", "rol", existing_type=sa.String(length=30), nullable=True)


def downgrade() -> None:
    # Si ya hay usuarios sin rol heredado, restaurar NOT NULL fallará.
    op.alter_column("usuarios", "rol", existing_type=sa.String(length=30), nullable=False)
    op.drop_index("ix_usuario_perfiles_perfil_id", table_name="usuario_perfiles")
    op.drop_table("usuario_perfiles")
    op.drop_table("perfil_permisos")
    op.drop_index("uq_perfiles_nombre_lower", table_name="perfiles")
    op.drop_table("perfiles")
    op.drop_table("permisos")
    op.drop_table("funcionalidades")
