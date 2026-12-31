"""Dependencias FastAPI de autoevaluación: repos y servicios."""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.services.cargar_mapa_perfil_estandares import (
    cargar_mapa_perfil_estandares,
)
from src.application.services.servicio_autoevaluaciones import ServicioAutoevaluaciones
from src.application.services.servicio_borrador_acciones import ServicioBorradorAcciones
from src.application.services.servicio_empresas import ServicioEmpresas
from src.application.services.servicio_planes_mejora import ServicioPlanesMejora
from src.domain.models.perfil_estandares import MapaPerfilEstandares
from src.domain.repositories.repositorio_accion_mejora import RepositorioAccionMejora
from src.domain.repositories.repositorio_autoevaluacion import RepositorioAutoevaluacion
from src.domain.repositories.repositorio_empresa import RepositorioEmpresa
from src.domain.repositories.repositorio_estandar_minimo import RepositorioEstandarMinimo
from src.domain.repositories.repositorio_parametro_normativo import RepositorioParametroNormativo
from src.domain.repositories.repositorio_plan_mejora import RepositorioPlanMejora
from src.infrastructure.database.sesion import obtener_sesion
from src.infrastructure.repositories.repositorio_accion_mejora_sqlalchemy import (
    RepositorioAccionMejoraSQLAlchemy,
)
from src.infrastructure.repositories.repositorio_autoevaluacion_sqlalchemy import (
    RepositorioAutoevaluacionSQLAlchemy,
)
from src.infrastructure.repositories.repositorio_empresa_sqlalchemy import (
    RepositorioEmpresaSQLAlchemy,
)
from src.infrastructure.repositories.repositorio_estandar_minimo_sqlalchemy import (
    RepositorioEstandarMinimoSQLAlchemy,
)
from src.infrastructure.repositories.repositorio_parametro_normativo_sqlalchemy import (
    RepositorioParametroNormativoSQLAlchemy,
)
from src.infrastructure.repositories.repositorio_plan_mejora_sqlalchemy import (
    RepositorioPlanMejoraSQLAlchemy,
)


def obtener_mapa_perfil_estandares() -> MapaPerfilEstandares:
    """Carga el mapa JSON de respaldo, sin caché de proceso."""
    return cargar_mapa_perfil_estandares()


def obtener_repositorio_empresa(
    sesion: AsyncSession = Depends(obtener_sesion),
) -> RepositorioEmpresa:
    """Ensambla la implementación SQLAlchemy del repositorio de empresas."""
    return RepositorioEmpresaSQLAlchemy(sesion)


def obtener_repositorio_estandar_minimo(
    sesion: AsyncSession = Depends(obtener_sesion),
) -> RepositorioEstandarMinimo:
    """Ensambla la implementación SQLAlchemy del catálogo de estándares."""
    return RepositorioEstandarMinimoSQLAlchemy(sesion)


def obtener_repositorio_autoevaluacion(
    sesion: AsyncSession = Depends(obtener_sesion),
) -> RepositorioAutoevaluacion:
    """Ensambla la implementación SQLAlchemy del agregado autoevaluación."""
    return RepositorioAutoevaluacionSQLAlchemy(sesion)


def obtener_repositorio_parametro(
    sesion: AsyncSession = Depends(obtener_sesion),
) -> RepositorioParametroNormativo:
    """Ensambla el repositorio de parámetros normativos."""
    return RepositorioParametroNormativoSQLAlchemy(sesion)


def obtener_servicio_empresas(
    repositorio: RepositorioEmpresa = Depends(obtener_repositorio_empresa),
) -> ServicioEmpresas:
    """Ensambla el servicio de empresas con su puerto de persistencia."""
    return ServicioEmpresas(repositorio=repositorio)


def obtener_servicio_autoevaluaciones(
    repositorio_autoevaluacion: RepositorioAutoevaluacion = Depends(
        obtener_repositorio_autoevaluacion
    ),
    repositorio_empresa: RepositorioEmpresa = Depends(obtener_repositorio_empresa),
    repositorio_estandar_minimo: RepositorioEstandarMinimo = Depends(
        obtener_repositorio_estandar_minimo
    ),
    mapa_perfil: MapaPerfilEstandares = Depends(obtener_mapa_perfil_estandares),
    repositorio_parametro: RepositorioParametroNormativo = Depends(obtener_repositorio_parametro),
) -> ServicioAutoevaluaciones:
    """Ensambla el servicio de autoevaluaciones con puertos y vigencia 0312."""
    return ServicioAutoevaluaciones(
        repositorio_autoevaluacion=repositorio_autoevaluacion,
        repositorio_empresa=repositorio_empresa,
        repositorio_estandar_minimo=repositorio_estandar_minimo,
        mapa_perfil=mapa_perfil,
        repositorio_parametro=repositorio_parametro,
    )


def obtener_repositorio_accion_mejora(
    sesion: AsyncSession = Depends(obtener_sesion),
) -> RepositorioAccionMejora:
    """Ensambla la implementación SQLAlchemy del borrador de acciones."""
    return RepositorioAccionMejoraSQLAlchemy(sesion)


def obtener_repositorio_plan_mejora(
    sesion: AsyncSession = Depends(obtener_sesion),
) -> RepositorioPlanMejora:
    """Ensambla la implementación SQLAlchemy del plan de mejora."""
    return RepositorioPlanMejoraSQLAlchemy(sesion)


def obtener_servicio_borrador_acciones(
    repositorio_plan: RepositorioPlanMejora = Depends(obtener_repositorio_plan_mejora),
    repositorio_autoevaluacion: RepositorioAutoevaluacion = Depends(
        obtener_repositorio_autoevaluacion
    ),
    repositorio_estandar: RepositorioEstandarMinimo = Depends(obtener_repositorio_estandar_minimo),
    repositorio_accion: RepositorioAccionMejora = Depends(obtener_repositorio_accion_mejora),
) -> ServicioBorradorAcciones:
    """Ensambla el caso de uso que genera el borrador."""
    return ServicioBorradorAcciones(
        repositorio_plan=repositorio_plan,
        repositorio_autoevaluacion=repositorio_autoevaluacion,
        repositorio_estandar=repositorio_estandar,
        repositorio_accion=repositorio_accion,
    )


def obtener_servicio_planes_mejora(
    repositorio_plan: RepositorioPlanMejora = Depends(obtener_repositorio_plan_mejora),
    repositorio_autoevaluacion: RepositorioAutoevaluacion = Depends(
        obtener_repositorio_autoevaluacion
    ),
) -> ServicioPlanesMejora:
    """Ensambla el servicio del plan con sus puertos."""
    return ServicioPlanesMejora(
        repositorio_plan=repositorio_plan,
        repositorio_autoevaluacion=repositorio_autoevaluacion,
    )
