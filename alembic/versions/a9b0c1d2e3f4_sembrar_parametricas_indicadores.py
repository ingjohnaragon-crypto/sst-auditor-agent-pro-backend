"""Siembra las paramétricas de indicadores SST y rellena el mapa de períodos.

Revision ID: a9b0c1d2e3f4
Revises: f8a9b0c1d2e3
Create Date: 2026-12-31

"""

from collections.abc import Sequence
from uuid import uuid4

import sqlalchemy as sa
from alembic import op
from src.domain.models.parametricas_indicadores import CODIGOS_INDICADORES
from src.infrastructure.database.semillas.semilla_parametricas import (
    SEMILLA_INDICADORES,
    VIGENCIA_DESDE_INDICADORES,
)

revision: str = "a9b0c1d2e3f4"
down_revision: str | None = "f8a9b0c1d2e3"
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
    for codigo, nombre, valor in SEMILLA_INDICADORES:
        existente = conexion.execute(
            sa.select(parametros.c.id).where(parametros.c.codigo == codigo)
        ).scalar_one_or_none()
        if existente is None:
            parametro_id = uuid4()
            conexion.execute(
                parametros.insert().values(
                    id=parametro_id,
                    codigo=codigo,
                    norma_origen="INDICADORES",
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
                vigencia_desde=VIGENCIA_DESDE_INDICADORES,
                vigencia_hasta=None,
                valor=valor,
                usada=False,
            )
        )
    mapa = _mapa_semilla(conexion)
    if not mapa:
        return
    periodos = sa.table(
        "periodos_indicador",
        sa.column("vigencias_indicadores", sa.JSON()),
    )
    conexion.execute(
        periodos.update()
        .where(periodos.c.vigencias_indicadores.is_(None))
        .values(vigencias_indicadores=mapa)
    )


def _mapa_semilla(conexion: sa.Connection) -> dict[str, str]:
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
    for codigo in CODIGOS_INDICADORES:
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
    periodos = sa.table(
        "periodos_indicador",
        sa.column("vigencias_indicadores", sa.JSON()),
    )
    conexion.execute(periodos.update().values(vigencias_indicadores=None))
    codigos = [codigo for codigo, _nombre, _valor in SEMILLA_INDICADORES]
    ids = [
        fila[0]
        for fila in conexion.execute(
            sa.select(parametros.c.id).where(parametros.c.codigo.in_(codigos))
        )
    ]
    if ids:
        conexion.execute(vigencias.delete().where(vigencias.c.parametro_id.in_(ids)))
        conexion.execute(parametros.delete().where(parametros.c.id.in_(ids)))
