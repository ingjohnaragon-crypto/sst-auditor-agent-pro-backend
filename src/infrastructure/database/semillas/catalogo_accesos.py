"""Catálogo idempotente de funcionalidades y permisos ya lanzados."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.models.codigos_permiso import ACCESOS_ADMINISTRAR
from src.domain.models.funcionalidad import Funcionalidad
from src.domain.models.permiso import Permiso
from src.infrastructure.repositories.repositorio_permiso_sqlalchemy import (
    RepositorioPermisoSQLAlchemy,
)


@dataclass(frozen=True)
class DefinicionFuncionalidad:
    """Fila del catálogo: código, nombre, orden y acciones."""

    codigo: str
    nombre: str
    orden: int
    acciones: tuple[str, ...]


CATALOGO_FUNCIONALIDADES: tuple[DefinicionFuncionalidad, ...] = (
    DefinicionFuncionalidad("inicio", "Inicio", 1, ("ver", "descargar")),
    DefinicionFuncionalidad("empresas", "Empresas", 2, ("crear",)),
    DefinicionFuncionalidad(
        "diagnostico",
        "Diagnóstico",
        3,
        ("ver", "crear", "editar", "finalizar", "descargar"),
    ),
    DefinicionFuncionalidad(
        "evidencias",
        "Evidencias",
        4,
        ("ver", "crear", "eliminar", "descargar"),
    ),
    DefinicionFuncionalidad(
        "planes_mejora",
        "Planes de mejora",
        5,
        ("ver", "crear", "editar", "eliminar"),
    ),
    DefinicionFuncionalidad(
        "matriz_riesgos",
        "Matriz de riesgos",
        6,
        ("ver", "crear", "editar", "eliminar"),
    ),
    DefinicionFuncionalidad(
        "archivos",
        "Archivos",
        7,
        ("ver", "crear", "eliminar", "descargar"),
    ),
    DefinicionFuncionalidad("documentos", "Documentos", 8, ("ver", "editar", "descargar")),
    DefinicionFuncionalidad("indicadores", "Indicadores", 9, ("ver", "crear")),
    DefinicionFuncionalidad("consulta_normativa", "Consulta normativa", 10, ("ver",)),
    DefinicionFuncionalidad("parametricas", "Paramétricas", 11, ("ver", "publicar")),
    DefinicionFuncionalidad("accesos", "Accesos", 12, ("administrar",)),
)


async def cargar_catalogo_accesos(sesion: AsyncSession) -> tuple[int, int]:
    """Inserta lo que falta y actualiza nombre y orden. Idempotente por código.

    Devuelve `(funcionalidades, permisos)` presentes al terminar.
    """
    repositorio = RepositorioPermisoSQLAlchemy(sesion)
    for definicion in CATALOGO_FUNCIONALIDADES:
        funcionalidad = await repositorio.guardar_funcionalidad(
            Funcionalidad.crear(definicion.codigo, definicion.nombre, definicion.orden)
        )
        if funcionalidad.id is None:
            raise RuntimeError(f"La funcionalidad {definicion.codigo} no quedó persistida")
        for accion in definicion.acciones:
            codigo = f"{definicion.codigo}.{accion}"
            await repositorio.guardar(
                Permiso.crear(
                    funcionalidad_id=funcionalidad.id,
                    funcionalidad_codigo=definicion.codigo,
                    accion=accion,
                    reservado=codigo == ACCESOS_ADMINISTRAR,
                )
            )
    funcionalidades = await repositorio.listar_funcionalidades()
    permisos = await repositorio.listar()
    return len(funcionalidades), len(permisos)
