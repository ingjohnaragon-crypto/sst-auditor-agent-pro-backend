"""Inserta el catálogo parametricas y lo concede solo a SUPERADMIN.

Revision ID: b0c1d2e3f4a5
Revises: a9b0c1d2e3f4
Create Date: 2026-12-31

"""

from collections.abc import Sequence
from uuid import uuid4

import sqlalchemy as sa
from alembic import op
from src.domain.models.codigos_permiso import PARAMETRICAS_PUBLICAR, PARAMETRICAS_VER
from src.domain.models.perfil import CODIGO_PERFIL_SUPERADMIN

revision: str = "b0c1d2e3f4a5"
down_revision: str | None = "a9b0c1d2e3f4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_CODIGOS = (PARAMETRICAS_VER, PARAMETRICAS_PUBLICAR)


def upgrade() -> None:
    conexion = op.get_bind()
    funcionalidades = sa.table(
        "funcionalidades",
        sa.column("id", sa.Uuid()),
        sa.column("codigo", sa.String()),
        sa.column("nombre", sa.String()),
        sa.column("orden", sa.Integer()),
    )
    permisos = sa.table(
        "permisos",
        sa.column("id", sa.Uuid()),
        sa.column("funcionalidad_id", sa.Uuid()),
        sa.column("accion", sa.String()),
        sa.column("codigo", sa.String()),
        sa.column("reservado", sa.Boolean()),
    )
    perfiles = sa.table(
        "perfiles",
        sa.column("id", sa.Uuid()),
        sa.column("codigo", sa.String()),
    )
    perfil_permisos = sa.table(
        "perfil_permisos",
        sa.column("perfil_id", sa.Uuid()),
        sa.column("permiso_id", sa.Uuid()),
    )

    funcionalidad_id = conexion.execute(
        sa.select(funcionalidades.c.id).where(funcionalidades.c.codigo == "parametricas")
    ).scalar_one_or_none()
    if funcionalidad_id is None:
        funcionalidad_id = uuid4()
        conexion.execute(
            funcionalidades.insert().values(
                id=funcionalidad_id,
                codigo="parametricas",
                nombre="Paramétricas",
                orden=11,
            )
        )
    conexion.execute(
        funcionalidades.update().where(funcionalidades.c.codigo == "accesos").values(orden=12)
    )

    ids_permiso: dict[str, object] = {}
    for accion, codigo in (("ver", PARAMETRICAS_VER), ("publicar", PARAMETRICAS_PUBLICAR)):
        existente = conexion.execute(
            sa.select(permisos.c.id).where(permisos.c.codigo == codigo)
        ).scalar_one_or_none()
        if existente is None:
            nuevo_id = uuid4()
            conexion.execute(
                permisos.insert().values(
                    id=nuevo_id,
                    funcionalidad_id=funcionalidad_id,
                    accion=accion,
                    codigo=codigo,
                    reservado=False,
                )
            )
            ids_permiso[codigo] = nuevo_id
        else:
            ids_permiso[codigo] = existente

    superadmin_id = conexion.execute(
        sa.select(perfiles.c.id).where(perfiles.c.codigo == CODIGO_PERFIL_SUPERADMIN)
    ).scalar_one_or_none()
    if superadmin_id is None:
        return
    for permiso_id in ids_permiso.values():
        ya = conexion.execute(
            sa.select(perfil_permisos.c.perfil_id).where(
                perfil_permisos.c.perfil_id == superadmin_id,
                perfil_permisos.c.permiso_id == permiso_id,
            )
        ).first()
        if ya is not None:
            continue
        conexion.execute(
            perfil_permisos.insert().values(perfil_id=superadmin_id, permiso_id=permiso_id)
        )


def downgrade() -> None:
    conexion = op.get_bind()
    permisos = sa.table(
        "permisos",
        sa.column("id", sa.Uuid()),
        sa.column("codigo", sa.String()),
    )
    perfil_permisos = sa.table(
        "perfil_permisos",
        sa.column("permiso_id", sa.Uuid()),
    )
    funcionalidades = sa.table(
        "funcionalidades",
        sa.column("codigo", sa.String()),
        sa.column("orden", sa.Integer()),
    )
    ids = [
        fila[0]
        for fila in conexion.execute(
            sa.select(permisos.c.id).where(permisos.c.codigo.in_(_CODIGOS))
        )
    ]
    if ids:
        conexion.execute(perfil_permisos.delete().where(perfil_permisos.c.permiso_id.in_(ids)))
        conexion.execute(permisos.delete().where(permisos.c.id.in_(ids)))
    conexion.execute(funcionalidades.delete().where(funcionalidades.c.codigo == "parametricas"))
    conexion.execute(
        funcionalidades.update().where(funcionalidades.c.codigo == "accesos").values(orden=11)
    )
