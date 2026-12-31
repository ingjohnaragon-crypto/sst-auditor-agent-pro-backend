"""Congela el mapa de vigencias en autoevaluación, matriz y período.

Revision ID: f8a9b0c1d2e3
Revises: e7f8a9b0c1d2
Create Date: 2026-12-31

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql
from src.domain.models.escalas_gtc45 import CODIGOS_GTC45
from src.domain.models.parametricas_res312 import CODIGOS_RES312

revision: str = "f8a9b0c1d2e3"
down_revision: str | None = "e7f8a9b0c1d2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_JSON = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def _mapa_semilla(conexion: sa.Connection, codigos: tuple[str, ...]) -> dict[str, str]:
    parametros = sa.table(
        "parametros_normativos",
        sa.column("id", sa.Uuid()),
        sa.column("codigo", sa.String()),
    )
    vigencias = sa.table(
        "vigencias_parametro",
        sa.column("id", sa.Uuid()),
        sa.column("parametro_id", sa.Uuid()),
        sa.column("vigencia_hasta", sa.Date()),
    )
    mapa: dict[str, str] = {}
    for codigo in codigos:
        parametro_id = conexion.execute(
            sa.select(parametros.c.id).where(parametros.c.codigo == codigo)
        ).scalar_one_or_none()
        if parametro_id is None:
            return {}
        vigencia_id = conexion.execute(
            sa.select(vigencias.c.id).where(
                vigencias.c.parametro_id == parametro_id,
                vigencias.c.vigencia_hasta.is_(None),
            )
        ).scalar_one_or_none()
        if vigencia_id is None:
            return {}
        mapa[codigo] = str(vigencia_id)
    return mapa


def upgrade() -> None:
    op.add_column("autoevaluaciones", sa.Column("vigencias_res312", _JSON, nullable=True))
    op.add_column("evaluaciones_riesgo", sa.Column("vigencias_gtc45", _JSON, nullable=True))
    op.add_column(
        "periodos_indicador",
        sa.Column("vigencias_indicadores", _JSON, nullable=True),
    )
    conexion = op.get_bind()
    mapa_res312 = _mapa_semilla(conexion, CODIGOS_RES312)
    mapa_gtc45 = _mapa_semilla(conexion, CODIGOS_GTC45)
    autoevaluaciones = sa.table(
        "autoevaluaciones",
        sa.column("vigencias_res312", _JSON),
    )
    evaluaciones = sa.table(
        "evaluaciones_riesgo",
        sa.column("vigencias_gtc45", _JSON),
    )
    conexion.execute(autoevaluaciones.update().values(vigencias_res312=mapa_res312))
    conexion.execute(evaluaciones.update().values(vigencias_gtc45=mapa_gtc45))
    op.alter_column(
        "autoevaluaciones",
        "vigencias_res312",
        existing_type=_JSON,
        nullable=False,
        server_default=sa.text("'{}'"),
    )
    op.alter_column(
        "evaluaciones_riesgo",
        "vigencias_gtc45",
        existing_type=_JSON,
        nullable=False,
        server_default=sa.text("'{}'"),
    )


def downgrade() -> None:
    op.drop_column("periodos_indicador", "vigencias_indicadores")
    op.drop_column("evaluaciones_riesgo", "vigencias_gtc45")
    op.drop_column("autoevaluaciones", "vigencias_res312")
