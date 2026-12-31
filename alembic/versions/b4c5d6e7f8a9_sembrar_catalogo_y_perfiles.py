"""Carga el catálogo de accesos, siembra perfiles y asigna usuarios por rol.

Revision ID: b4c5d6e7f8a9
Revises: a3b4c5d6e7f8
Create Date: 2026-12-30

"""

from collections.abc import Sequence
from uuid import uuid4

import sqlalchemy as sa
from alembic import op
from src.domain.models.codigos_permiso import (
    ACCESOS_ADMINISTRAR,
    PARAMETRICAS_PUBLICAR,
    PARAMETRICAS_VER,
)
from src.infrastructure.database.semillas.catalogo_accesos import CATALOGO_FUNCIONALIDADES
from src.infrastructure.database.semillas.perfiles_accesos import (
    DEFINICION_PERFILES,
    PERMISOS_CONSULTA,
)

revision: str = "b4c5d6e7f8a9"
down_revision: str | None = "a3b4c5d6e7f8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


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
        sa.column("nombre", sa.String()),
        sa.column("descripcion", sa.String()),
        sa.column("es_sistema", sa.Boolean()),
    )
    perfil_permisos = sa.table(
        "perfil_permisos",
        sa.column("perfil_id", sa.Uuid()),
        sa.column("permiso_id", sa.Uuid()),
    )
    usuario_perfiles = sa.table(
        "usuario_perfiles",
        sa.column("usuario_id", sa.Uuid()),
        sa.column("perfil_id", sa.Uuid()),
    )
    usuarios = sa.table(
        "usuarios",
        sa.column("id", sa.Uuid()),
        sa.column("rol", sa.String()),
    )

    ids_funcionalidad: dict[str, object] = {}
    for definicion in CATALOGO_FUNCIONALIDADES:
        existente = conexion.execute(
            sa.select(funcionalidades.c.id).where(funcionalidades.c.codigo == definicion.codigo)
        ).scalar_one_or_none()
        if existente is None:
            nuevo_id = uuid4()
            conexion.execute(
                funcionalidades.insert().values(
                    id=nuevo_id,
                    codigo=definicion.codigo,
                    nombre=definicion.nombre,
                    orden=definicion.orden,
                )
            )
            ids_funcionalidad[definicion.codigo] = nuevo_id
        else:
            ids_funcionalidad[definicion.codigo] = existente
            conexion.execute(
                funcionalidades.update()
                .where(funcionalidades.c.codigo == definicion.codigo)
                .values(nombre=definicion.nombre, orden=definicion.orden)
            )

    ids_permiso: dict[str, object] = {}
    for definicion in CATALOGO_FUNCIONALIDADES:
        for accion in definicion.acciones:
            codigo = f"{definicion.codigo}.{accion}"
            existente = conexion.execute(
                sa.select(permisos.c.id).where(permisos.c.codigo == codigo)
            ).scalar_one_or_none()
            if existente is None:
                nuevo_id = uuid4()
                conexion.execute(
                    permisos.insert().values(
                        id=nuevo_id,
                        funcionalidad_id=ids_funcionalidad[definicion.codigo],
                        accion=accion,
                        codigo=codigo,
                        reservado=codigo == ACCESOS_ADMINISTRAR,
                    )
                )
                ids_permiso[codigo] = nuevo_id
            else:
                ids_permiso[codigo] = existente

    ids_perfil: dict[str, object] = {}
    for codigo, nombre, es_sistema in DEFINICION_PERFILES:
        existente = conexion.execute(
            sa.select(perfiles.c.id).where(perfiles.c.codigo == codigo)
        ).scalar_one_or_none()
        if existente is None:
            nuevo_id = uuid4()
            conexion.execute(
                perfiles.insert().values(
                    id=nuevo_id,
                    codigo=codigo,
                    nombre=nombre,
                    descripcion=None,
                    es_sistema=es_sistema,
                )
            )
            ids_perfil[codigo] = nuevo_id
            if codigo == "SUPERADMIN":
                codigos = list(ids_permiso)
            elif codigo == "CONSULTA":
                codigos = [item for item in ids_permiso if item in PERMISOS_CONSULTA]
            else:
                excluidos = {ACCESOS_ADMINISTRAR, PARAMETRICAS_VER, PARAMETRICAS_PUBLICAR}
                codigos = [item for item in ids_permiso if item not in excluidos]
            for codigo_permiso in codigos:
                conexion.execute(
                    perfil_permisos.insert().values(
                        perfil_id=nuevo_id,
                        permiso_id=ids_permiso[codigo_permiso],
                    )
                )
        else:
            ids_perfil[codigo] = existente

    filas_usuario = conexion.execute(
        sa.select(usuarios.c.id, usuarios.c.rol).where(usuarios.c.rol.is_not(None))
    )
    for usuario_id, rol in filas_usuario:
        perfil_id = ids_perfil.get(rol)
        if perfil_id is None:
            continue
        ya_asignado = conexion.execute(
            sa.select(usuario_perfiles.c.usuario_id).where(
                usuario_perfiles.c.usuario_id == usuario_id
            )
        ).first()
        if ya_asignado is not None:
            continue
        conexion.execute(
            usuario_perfiles.insert().values(usuario_id=usuario_id, perfil_id=perfil_id)
        )


def downgrade() -> None:
    conexion = op.get_bind()
    conexion.execute(sa.text("DELETE FROM usuario_perfiles"))
    conexion.execute(sa.text("DELETE FROM perfil_permisos"))
    conexion.execute(sa.text("DELETE FROM perfiles"))
    conexion.execute(sa.text("DELETE FROM permisos"))
    conexion.execute(sa.text("DELETE FROM funcionalidades"))
