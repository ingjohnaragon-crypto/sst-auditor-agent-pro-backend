"""Pruebas unitarias de `ServicioMatrizRiesgos` — repositorios mockeados."""

from datetime import UTC, date, datetime
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from src.application.dto.matriz_riesgo import (
    SolicitudCrearProcesoActividad,
    SolicitudUpsertEvaluacion,
)
from src.application.services.servicio_matriz_riesgos import ServicioMatrizRiesgos
from src.domain.exceptions.autoevaluacion import EmpresaNoEncontradaError
from src.domain.exceptions.matriz_riesgo import (
    ControlNoEncontradoError,
    EvaluacionNoEncontradaError,
    PeligroNoEncontradoError,
    ProcesoNoEncontradoError,
)
from src.domain.models.escalas_gtc45 import (
    BANDAS_NP_SEMILLA,
    CODIGO_GTC45_BANDAS_NP,
    CODIGO_GTC45_NC,
    CODIGO_GTC45_ND,
    CODIGO_GTC45_NE,
    CODIGO_GTC45_UMBRALES_NR,
    UMBRALES_NR_SEMILLA,
)
from src.domain.models.evaluacion_riesgo import EvaluacionRiesgo
from src.domain.models.gtc45 import ClasificacionPeligro
from src.domain.models.parametro_normativo import ParametroNormativo
from src.domain.models.peligro import Peligro
from src.domain.models.proceso_actividad import ProcesoActividad
from src.domain.models.vigencia_parametro import VigenciaParametro


@pytest.fixture
def repos() -> dict[str, AsyncMock]:
    return {
        "empresa": AsyncMock(),
        "proceso": AsyncMock(),
        "peligro": AsyncMock(),
        "evaluacion": AsyncMock(),
        "control": AsyncMock(),
    }


@pytest.fixture
def servicio(repos: dict[str, AsyncMock]) -> ServicioMatrizRiesgos:
    return ServicioMatrizRiesgos(
        repositorio_empresa=repos["empresa"],
        repositorio_proceso=repos["proceso"],
        repositorio_peligro=repos["peligro"],
        repositorio_evaluacion=repos["evaluacion"],
        repositorio_control=repos["control"],
    )


def _proceso(empresa_id: object | None = None) -> ProcesoActividad:
    proceso = ProcesoActividad.crear(
        empresa_id=empresa_id or uuid4(),
        nombre="Soldadura",
        es_rutinaria=True,
        zona_lugar="Taller",
    )
    proceso.id = uuid4()
    proceso.fecha_creacion = datetime.now(UTC)
    proceso.fecha_actualizacion = datetime.now(UTC)
    return proceso


def _peligro(proceso_id: object | None = None) -> Peligro:
    peligro = Peligro.crear(
        proceso_actividad_id=proceso_id or uuid4(),
        clasificacion=ClasificacionPeligro.FISICO,
        descripcion="Ruido",
        efectos_posibles=None,
    )
    peligro.id = uuid4()
    peligro.fecha_creacion = datetime.now(UTC)
    peligro.fecha_actualizacion = datetime.now(UTC)
    return peligro


async def test_should_lanzar_empresa_no_encontrada_when_crear_proceso(
    servicio: ServicioMatrizRiesgos,
    repos: dict[str, AsyncMock],
) -> None:
    repos["empresa"].buscar_por_id.return_value = None

    with pytest.raises(EmpresaNoEncontradaError):
        await servicio.crear_proceso(
            uuid4(),
            SolicitudCrearProcesoActividad(nombre="X", es_rutinaria=True),
        )


async def test_should_lanzar_proceso_no_encontrado_when_obtener(
    servicio: ServicioMatrizRiesgos,
    repos: dict[str, AsyncMock],
) -> None:
    repos["proceso"].buscar_por_id.return_value = None

    with pytest.raises(ProcesoNoEncontradoError):
        await servicio.obtener_proceso(uuid4())


async def test_should_lanzar_peligro_no_encontrado_when_obtener(
    servicio: ServicioMatrizRiesgos,
    repos: dict[str, AsyncMock],
) -> None:
    repos["peligro"].buscar_por_id.return_value = None

    with pytest.raises(PeligroNoEncontradoError):
        await servicio.obtener_peligro(uuid4())


async def test_should_lanzar_evaluacion_no_encontrada_when_obtener(
    servicio: ServicioMatrizRiesgos,
    repos: dict[str, AsyncMock],
) -> None:
    peligro = _peligro()
    repos["peligro"].buscar_por_id.return_value = peligro
    repos["evaluacion"].buscar_por_peligro.return_value = None

    with pytest.raises(EvaluacionNoEncontradaError):
        await servicio.obtener_evaluacion(peligro.id)  # type: ignore[arg-type]


async def test_should_lanzar_control_no_encontrado_when_eliminar(
    servicio: ServicioMatrizRiesgos,
    repos: dict[str, AsyncMock],
) -> None:
    repos["control"].eliminar.return_value = False

    with pytest.raises(ControlNoEncontradoError):
        await servicio.eliminar_control(uuid4())


async def test_should_crear_evaluacion_when_upsert_sin_existente(
    servicio: ServicioMatrizRiesgos,
    repos: dict[str, AsyncMock],
) -> None:
    peligro = _peligro()
    repos["peligro"].buscar_por_id.return_value = peligro
    repos["evaluacion"].buscar_por_peligro.return_value = None

    async def _guardar(evaluacion: EvaluacionRiesgo) -> EvaluacionRiesgo:
        evaluacion.id = uuid4()
        return evaluacion

    repos["evaluacion"].guardar.side_effect = _guardar

    respuesta, creado = await servicio.upsert_evaluacion(
        peligro.id,  # type: ignore[arg-type]
        SolicitudUpsertEvaluacion(
            nivel_deficiencia=2,
            nivel_exposicion=2,
            nivel_consecuencia=25,
        ),
    )

    assert creado is True
    assert respuesta.nivel_riesgo == 100
    assert respuesta.interpretacion_nr == "III"


async def test_should_actualizar_evaluacion_when_upsert_con_existente(
    servicio: ServicioMatrizRiesgos,
    repos: dict[str, AsyncMock],
) -> None:
    peligro = _peligro()
    existente = EvaluacionRiesgo.crear(
        peligro_id=peligro.id,  # type: ignore[arg-type]
        nivel_deficiencia=10,
        nivel_exposicion=4,
        nivel_consecuencia=100,
    )
    existente.id = uuid4()
    repos["peligro"].buscar_por_id.return_value = peligro
    repos["evaluacion"].buscar_por_peligro.return_value = existente
    repos["evaluacion"].guardar.side_effect = lambda e: e

    respuesta, creado = await servicio.upsert_evaluacion(
        peligro.id,  # type: ignore[arg-type]
        SolicitudUpsertEvaluacion(
            nivel_deficiencia=0,
            nivel_exposicion=4,
            nivel_consecuencia=100,
        ),
    )

    assert creado is False
    assert respuesta.nivel_riesgo == 0
    assert respuesta.interpretacion_nr == "IV"


async def test_should_aceptar_nd_when_vigencia_activa_lo_incluye(
    repos: dict[str, AsyncMock],
) -> None:
    valores = {
        CODIGO_GTC45_ND: [10, 6, 5, 2, 0],
        CODIGO_GTC45_NE: [4, 3, 2, 1],
        CODIGO_GTC45_NC: [100, 60, 25, 10],
        CODIGO_GTC45_BANDAS_NP: list(BANDAS_NP_SEMILLA),
        CODIGO_GTC45_UMBRALES_NR: UMBRALES_NR_SEMILLA,
    }
    parametros: dict[str, ParametroNormativo] = {}
    vigencias: dict[object, VigenciaParametro] = {}
    for codigo, valor in valores.items():
        parametro = ParametroNormativo.crear(codigo, "GTC45", codigo)
        parametro.id = uuid4()
        parametros[codigo] = parametro
        vigencia = VigenciaParametro.crear(parametro.id, date(2026, 1, 1), valor)
        vigencias[parametro.id] = vigencia

    repo_parametro = AsyncMock()
    repo_parametro.buscar_por_codigo.side_effect = lambda codigo: parametros.get(codigo)
    repo_parametro.obtener_vigencia_activa.side_effect = lambda parametro_id, fecha: vigencias.get(
        parametro_id
    )
    servicio = ServicioMatrizRiesgos(
        repositorio_empresa=repos["empresa"],
        repositorio_proceso=repos["proceso"],
        repositorio_peligro=repos["peligro"],
        repositorio_evaluacion=repos["evaluacion"],
        repositorio_control=repos["control"],
        repositorio_parametro=repo_parametro,
    )
    peligro = _peligro()
    repos["peligro"].buscar_por_id.return_value = peligro
    repos["evaluacion"].buscar_por_peligro.return_value = None

    async def _guardar(evaluacion: EvaluacionRiesgo) -> EvaluacionRiesgo:
        evaluacion.id = uuid4()
        return evaluacion

    repos["evaluacion"].guardar.side_effect = _guardar
    respuesta, creado = await servicio.upsert_evaluacion(
        peligro.id,  # type: ignore[arg-type]
        SolicitudUpsertEvaluacion(
            nivel_deficiencia=5,
            nivel_exposicion=2,
            nivel_consecuencia=10,
        ),
    )
    assert creado is True
    assert respuesta.nivel_deficiencia == 5
    assert respuesta.nivel_riesgo == 100
    assert respuesta.vigencias_gtc45 == {}
