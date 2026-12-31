"""Siembra las paramétricas de la Resolución 0312 y su primera vigencia.

Revision ID: e7f8a9b0c1d2
Revises: d6e7f8a9b0c1
Create Date: 2026-12-31

"""

from collections.abc import Sequence
from uuid import uuid4

import sqlalchemy as sa
from alembic import op
from src.infrastructure.database.semillas.semilla_parametricas import (
    SEMILLA_RES312,
    VIGENCIA_DESDE_RES312,
)

revision: str = "e7f8a9b0c1d2"
down_revision: str | None = "d6e7f8a9b0c1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conexion = op.get_bind()
    parametros = sa.table(
        "parametros_normativos",
        sa.column("id", sa.Uuid()),
        sa.column("codigo", sa.String()),
        sa.column("norma_origen", sa.String()),
        sa.column("nombre", sa.String()),
    )
    vigencias = sa.table(
        "vigencias_parametro",
        sa.column("id", sa.Uuid()),
        sa.column("parametro_id", sa.Uuid()),
        sa.column("vigencia_desde", sa.Date()),
        sa.column("vigencia_hasta", sa.Date()),
        sa.column("valor", sa.JSON()),
        sa.column("usada", sa.Boolean()),
    )
    for codigo, nombre, valor in SEMILLA_RES312:
        existente = conexion.execute(
            sa.select(parametros.c.id).where(parametros.c.codigo == codigo)
        ).scalar_one_or_none()
        if existente is None:
            parametro_id = uuid4()
            conexion.execute(
                parametros.insert().values(
                    id=parametro_id,
                    codigo=codigo,
                    norma_origen="RES312",
                    nombre=nombre,
                )
            )
        else:
            parametro_id = existente
        ya_tiene = conexion.execute(
            sa.select(vigencias.c.id).where(vigencias.c.parametro_id == parametro_id)
        ).first()
        if ya_tiene is not None:
            continue
        conexion.execute(
            vigencias.insert().values(
                id=uuid4(),
                parametro_id=parametro_id,
                vigencia_desde=VIGENCIA_DESDE_RES312,
                vigencia_hasta=None,
                valor=valor,
                usada=False,
            )
        )


def downgrade() -> None:
    conexion = op.get_bind()
    parametros = sa.table(
        "parametros_normativos",
        sa.column("id", sa.Uuid()),
        sa.column("codigo", sa.String()),
    )
    vigencias = sa.table(
        "vigencias_parametro",
        sa.column("parametro_id", sa.Uuid()),
    )
    codigos = [codigo for codigo, _nombre, _valor in SEMILLA_RES312]
    ids = [
        fila[0]
        for fila in conexion.execute(
            sa.select(parametros.c.id).where(parametros.c.codigo.in_(codigos))
        )
    ]
    if ids:
        conexion.execute(vigencias.delete().where(vigencias.c.parametro_id.in_(ids)))
        conexion.execute(parametros.delete().where(parametros.c.id.in_(ids)))
