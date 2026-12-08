"""Crea la tabla de períodos de indicadores de accidentalidad.

Revision ID: e1f2a3b4c5d6
Revises: d0e1f2a3b4c5
Create Date: 2026-12-08

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e1f2a3b4c5d6"
down_revision: str | None = "d0e1f2a3b4c5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "periodos_indicador",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("empresa_id", sa.Uuid(), nullable=False),
        sa.Column("anio", sa.Integer(), nullable=False),
        sa.Column("mes", sa.Integer(), nullable=False),
        sa.Column("numero_accidentes", sa.Integer(), nullable=False),
        sa.Column("dias_incapacidad", sa.Integer(), nullable=False),
        sa.Column("dias_cargados", sa.Integer(), nullable=False),
        sa.Column("horas_trabajadas", sa.Numeric(14, 2), nullable=False),
        sa.Column("periodos_transcurridos", sa.Integer(), nullable=False),
        sa.Column("periodos_totales", sa.Integer(), nullable=False),
        sa.Column("tasa_frecuencia", sa.Numeric(14, 2), nullable=False),
        sa.Column("tasa_severidad", sa.Numeric(14, 2), nullable=False),
        sa.Column("frecuencia_proyectada", sa.Numeric(14, 2), nullable=False),
        sa.Column("severidad_proyectada", sa.Numeric(14, 2), nullable=False),
        sa.Column("meta_frecuencia", sa.Numeric(14, 2), nullable=False),
        sa.Column("sentido_frecuencia", sa.String(length=20), nullable=False),
        sa.Column("frecuencia_cumplida", sa.Boolean(), nullable=False),
        sa.Column("desviacion_absoluta_frecuencia", sa.Numeric(14, 2), nullable=False),
        sa.Column("desviacion_porcentual_frecuencia", sa.Numeric(14, 2), nullable=True),
        sa.Column("meta_severidad", sa.Numeric(14, 2), nullable=False),
        sa.Column("sentido_severidad", sa.String(length=20), nullable=False),
        sa.Column("severidad_cumplida", sa.Boolean(), nullable=False),
        sa.Column("desviacion_absoluta_severidad", sa.Numeric(14, 2), nullable=False),
        sa.Column("desviacion_porcentual_severidad", sa.Numeric(14, 2), nullable=True),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "fecha_actualizacion",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["empresa_id"], ["empresas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "empresa_id",
            "anio",
            "mes",
            name="uq_periodos_indicador_empresa_periodo",
        ),
    )
    op.create_index(
        "ix_periodos_indicador_empresa_id",
        "periodos_indicador",
        ["empresa_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_periodos_indicador_empresa_id", table_name="periodos_indicador")
    op.drop_table("periodos_indicador")
