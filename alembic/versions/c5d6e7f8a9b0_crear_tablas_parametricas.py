"""Crea tablas de parámetros normativos y vigencias.

Revision ID: c5d6e7f8a9b0
Revises: b4c5d6e7f8a9
Create Date: 2026-12-31

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c5d6e7f8a9b0"
down_revision: str | None = "b4c5d6e7f8a9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "parametros_normativos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("codigo", sa.String(length=80), nullable=False),
        sa.Column("norma_origen", sa.String(length=20), nullable=False),
        sa.Column("nombre", sa.String(length=150), nullable=False),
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
        "ix_parametros_normativos_norma_origen",
        "parametros_normativos",
        ["norma_origen"],
    )
    op.create_table(
        "vigencias_parametro",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("parametro_id", sa.Uuid(), nullable=False),
        sa.Column("vigencia_desde", sa.Date(), nullable=False),
        sa.Column("vigencia_hasta", sa.Date(), nullable=True),
        sa.Column(
            "valor",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("publicada_por", sa.Uuid(), nullable=True),
        sa.Column(
            "publicada_en",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("usada", sa.Boolean(), nullable=False, server_default=sa.false()),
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
        sa.CheckConstraint(
            "vigencia_hasta IS NULL OR vigencia_hasta >= vigencia_desde",
            name="ck_vigencias_parametro_intervalo",
        ),
        sa.ForeignKeyConstraint(["parametro_id"], ["parametros_normativos.id"]),
        sa.ForeignKeyConstraint(["publicada_por"], ["usuarios.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "parametro_id",
            "vigencia_desde",
            name="uq_vigencias_parametro_desde",
        ),
    )
    op.create_index(
        "ix_vigencias_parametro_parametro_id",
        "vigencias_parametro",
        ["parametro_id"],
    )
    op.create_index(
        "uq_vigencias_parametro_abierta",
        "vigencias_parametro",
        ["parametro_id"],
        unique=True,
        postgresql_where=sa.text("vigencia_hasta IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_vigencias_parametro_abierta", table_name="vigencias_parametro")
    op.drop_index("ix_vigencias_parametro_parametro_id", table_name="vigencias_parametro")
    op.drop_table("vigencias_parametro")
    op.drop_index("ix_parametros_normativos_norma_origen", table_name="parametros_normativos")
    op.drop_table("parametros_normativos")
