"""Crea tablas de auditoría de sugerencias y consultas normativas.

Revision ID: f2a3b4c5d6e7
Revises: e1f2a3b4c5d6
Create Date: 2026-12-29

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f2a3b4c5d6e7"
down_revision: str | None = "e1f2a3b4c5d6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "solicitudes_sugerencia",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("empresa_id", sa.Uuid(), nullable=False),
        sa.Column("peligro_id", sa.Uuid(), nullable=True),
        sa.Column("evaluacion_id", sa.Uuid(), nullable=True),
        sa.Column("tipo", sa.String(length=20), nullable=False),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"]),
        sa.ForeignKeyConstraint(["empresa_id"], ["empresas.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["peligro_id"], ["peligros.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["evaluacion_id"], ["evaluaciones_riesgo.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_solicitudes_sugerencia_usuario_id",
        "solicitudes_sugerencia",
        ["usuario_id"],
        unique=False,
    )
    op.create_index(
        "ix_solicitudes_sugerencia_empresa_id",
        "solicitudes_sugerencia",
        ["empresa_id"],
        unique=False,
    )

    op.create_table(
        "consultas_normativas",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("empresa_id", sa.Uuid(), nullable=False),
        sa.Column("pregunta", sa.Text(), nullable=False),
        sa.Column("respuesta", sa.Text(), nullable=False),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"]),
        sa.ForeignKeyConstraint(["empresa_id"], ["empresas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_consultas_normativas_usuario_id",
        "consultas_normativas",
        ["usuario_id"],
        unique=False,
    )
    op.create_index(
        "ix_consultas_normativas_empresa_id",
        "consultas_normativas",
        ["empresa_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_consultas_normativas_empresa_id", table_name="consultas_normativas")
    op.drop_index("ix_consultas_normativas_usuario_id", table_name="consultas_normativas")
    op.drop_table("consultas_normativas")
    op.drop_index("ix_solicitudes_sugerencia_empresa_id", table_name="solicitudes_sugerencia")
    op.drop_index("ix_solicitudes_sugerencia_usuario_id", table_name="solicitudes_sugerencia")
    op.drop_table("solicitudes_sugerencia")
