"""Semilla idempotente de perfiles iniciales y asignación por rol heredado."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.models.codigos_permiso import (
    ACCESOS_ADMINISTRAR,
    ARCHIVOS_DESCARGAR,
    ARCHIVOS_VER,
    CONSULTA_NORMATIVA_VER,
    DIAGNOSTICO_DESCARGAR,
    DIAGNOSTICO_VER,
    DOCUMENTOS_DESCARGAR,
    DOCUMENTOS_VER,
    EVIDENCIAS_VER,
    INDICADORES_VER,
    INICIO_DESCARGAR,
    INICIO_VER,
    MATRIZ_RIESGOS_VER,
    PARAMETRICAS_PUBLICAR,
    PARAMETRICAS_VER,
    PLANES_MEJORA_VER,
)
from src.domain.models.perfil import CODIGO_PERFIL_SUPERADMIN, Perfil
from src.domain.models.permiso import Permiso
from src.infrastructure.database.modelos.usuario_orm import UsuarioORM
from src.infrastructure.database.semillas.catalogo_accesos import cargar_catalogo_accesos
from src.infrastructure.repositories.repositorio_perfil_sqlalchemy import (
    RepositorioPerfilSQLAlchemy,
)
from src.infrastructure.repositories.repositorio_permiso_sqlalchemy import (
    RepositorioPermisoSQLAlchemy,
)
from src.infrastructure.repositories.repositorio_usuario_sqlalchemy import (
    RepositorioUsuarioSQLAlchemy,
)

PERMISOS_CONSULTA: frozenset[str] = frozenset(
    {
        INICIO_VER,
        INICIO_DESCARGAR,
        DIAGNOSTICO_VER,
        DIAGNOSTICO_DESCARGAR,
        EVIDENCIAS_VER,
        PLANES_MEJORA_VER,
        MATRIZ_RIESGOS_VER,
        ARCHIVOS_VER,
        ARCHIVOS_DESCARGAR,
        DOCUMENTOS_VER,
        DOCUMENTOS_DESCARGAR,
        INDICADORES_VER,
        CONSULTA_NORMATIVA_VER,
    }
)

DEFINICION_PERFILES: tuple[tuple[str, str, bool], ...] = (
    (CODIGO_PERFIL_SUPERADMIN, "Superadministrador", True),
    ("ADMINISTRADOR", "Administrador", False),
    ("AUDITOR_SST", "Auditor SST", False),
    ("CONSULTA", "Consulta", False),
)


def _permisos_iniciales(codigo_perfil: str, catalogo: list[Permiso]) -> list[Permiso]:
    if codigo_perfil == CODIGO_PERFIL_SUPERADMIN:
        return list(catalogo)
    if codigo_perfil == "CONSULTA":
        return [permiso for permiso in catalogo if permiso.codigo in PERMISOS_CONSULTA]
    excluidos = {ACCESOS_ADMINISTRAR, PARAMETRICAS_VER, PARAMETRICAS_PUBLICAR}
    return [permiso for permiso in catalogo if permiso.codigo not in excluidos]


async def sembrar_perfiles_accesos(sesion: AsyncSession) -> None:
    """Carga catálogo, crea perfiles faltantes y asigna usuarios según su rol.

    Los permisos iniciales solo se asignan cuando el perfil se crea. Repetir la
    semilla no restaura permisos que el superadministrador haya quitado.
    """
    await cargar_catalogo_accesos(sesion)
    repo_permiso = RepositorioPermisoSQLAlchemy(sesion)
    repo_perfil = RepositorioPerfilSQLAlchemy(sesion)
    repo_usuario = RepositorioUsuarioSQLAlchemy(sesion)
    catalogo = await repo_permiso.listar()

    for codigo, nombre, es_sistema in DEFINICION_PERFILES:
        existente = await repo_perfil.buscar_por_codigo(codigo)
        if existente is not None:
            continue
        perfil = Perfil.crear(codigo=codigo, nombre=nombre, es_sistema=es_sistema)
        iniciales = _permisos_iniciales(codigo, catalogo)
        if es_sistema:
            perfil.permisos = iniciales
        else:
            perfil.reemplazar_permisos(iniciales, catalogo)
        await repo_perfil.guardar(perfil)

    consulta = select(UsuarioORM).where(UsuarioORM.rol.is_not(None))
    filas = (await sesion.execute(consulta)).scalars().all()
    for fila in filas:
        if fila.rol is None:
            continue
        perfil_rol = await repo_perfil.buscar_por_codigo(fila.rol)
        if perfil_rol is None or perfil_rol.id is None:
            continue
        actuales = await repo_usuario.obtener_perfiles(fila.id)
        if actuales:
            continue
        await repo_usuario.reemplazar_perfiles(fila.id, [perfil_rol.id])
