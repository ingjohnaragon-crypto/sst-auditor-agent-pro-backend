"""Router agregador — centraliza el registro de subrouters por dominio.

Para añadir un nuevo dominio (por ejemplo `audits`), basta con:
1. Crear `src/presentation/routers/audits_router.py` con su propio `APIRouter`.
2. Añadir una línea de `include_router` aquí abajo, con su prefijo y tags:

    from src.presentation.routers.audits_router import router as audits_router
    api_router.include_router(
        audits_router, prefix=f"{settings.api_prefix}/audits", tags=["Audits"]
    )

No es necesario modificar `src/main.py`.
"""

from fastapi import APIRouter

from src.infrastructure.config.settings import get_settings
from src.presentation.routers.accesos_router import router as accesos_router
from src.presentation.routers.acciones_mejora_router import (
    router as acciones_mejora_router,
)
from src.presentation.routers.archivos_documentales_router import (
    router as archivos_documentales_router,
)
from src.presentation.routers.asistencia_riesgo_router import (
    router as asistencia_riesgo_router,
)
from src.presentation.routers.auth_router import router as auth_router
from src.presentation.routers.autoevaluaciones_router import (
    router as autoevaluaciones_router,
)
from src.presentation.routers.catalogo_documentos_router import (
    router as catalogo_documentos_router,
)
from src.presentation.routers.documentos_empresa_router import (
    router as documentos_empresa_router,
)
from src.presentation.routers.empresas_router import router as empresas_router
from src.presentation.routers.estandares_router import router as estandares_router
from src.presentation.routers.evidencias_router import (
    router as evidencias_router,
)
from src.presentation.routers.evidencias_router import (
    router_descargas as descargas_evidencia_router,
)
from src.presentation.routers.evidencias_router import (
    router_por_calificacion as evidencias_por_calificacion_router,
)
from src.presentation.routers.health_router import router as health_router
from src.presentation.routers.indicadores_router import router as indicadores_router
from src.presentation.routers.matriz_riesgos_router import (
    router as matriz_riesgos_router,
)
from src.presentation.routers.parametricas_router import router as parametricas_router
from src.presentation.routers.ping_router import router as ping_router
from src.presentation.routers.planes_mejora_router import (
    router as planes_mejora_router,
)
from src.presentation.routers.planes_mejora_router import (
    router_por_autoevaluacion as planes_por_autoevaluacion_router,
)
from src.presentation.routers.reportes_router import (
    router_autoevaluaciones as reportes_autoevaluaciones_router,
)
from src.presentation.routers.reportes_router import (
    router_empresas as reportes_empresas_router,
)
from src.presentation.routers.resumen_ejecutivo_router import (
    router as resumen_ejecutivo_router,
)

settings = get_settings()

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(ping_router, prefix=settings.api_prefix)
api_router.include_router(auth_router, prefix=settings.api_prefix)
api_router.include_router(empresas_router, prefix=settings.api_prefix)
api_router.include_router(accesos_router, prefix=settings.api_prefix)
api_router.include_router(indicadores_router, prefix=settings.api_prefix)
api_router.include_router(parametricas_router, prefix=settings.api_prefix)
api_router.include_router(archivos_documentales_router, prefix=settings.api_prefix)
api_router.include_router(catalogo_documentos_router, prefix=settings.api_prefix)
api_router.include_router(documentos_empresa_router, prefix=settings.api_prefix)
api_router.include_router(resumen_ejecutivo_router, prefix=settings.api_prefix)
api_router.include_router(autoevaluaciones_router, prefix=settings.api_prefix)
api_router.include_router(planes_por_autoevaluacion_router, prefix=settings.api_prefix)
api_router.include_router(planes_mejora_router, prefix=settings.api_prefix)
api_router.include_router(acciones_mejora_router, prefix=settings.api_prefix)
api_router.include_router(estandares_router, prefix=settings.api_prefix)
api_router.include_router(evidencias_por_calificacion_router, prefix=settings.api_prefix)
api_router.include_router(evidencias_router, prefix=settings.api_prefix)
api_router.include_router(descargas_evidencia_router, prefix=settings.api_prefix)
api_router.include_router(matriz_riesgos_router, prefix=settings.api_prefix)
api_router.include_router(asistencia_riesgo_router, prefix=settings.api_prefix)
api_router.include_router(reportes_autoevaluaciones_router, prefix=settings.api_prefix)
api_router.include_router(reportes_empresas_router, prefix=settings.api_prefix)
