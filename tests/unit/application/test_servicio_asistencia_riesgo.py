"""Servicio de asistencia: sugiere sin persistir evaluación ni controles."""

from datetime import date
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from src.application.services.servicio_asistencia_riesgo import ServicioAsistenciaRiesgo
from src.domain.exceptions.asistencia_riesgo import SugerenciaInvalidaError
from src.domain.exceptions.matriz_riesgo import (
    EvaluacionNoEncontradaError,
    PeligroNoEncontradoError,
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
from src.domain.models.parametro_normativo import ParametroNormativo
from src.domain.models.peligro import Peligro
from src.domain.models.proceso_actividad import ProcesoActividad
from src.domain.models.usuario import RolUsuario, Usuario
from src.domain.models.vigencia_parametro import VigenciaParametro
from src.infrastructure.modelo.proveedor_modelo_memoria import ProveedorModeloMemoria


def _usuario() -> Usuario:
    usuario = Usuario.crear(
        nombre_completo="Auditor",
        correo="auditor@empresa.com",
        hash_contrasena="hash",
        rol=RolUsuario.AUDITOR_SST,
    )
    usuario.id = uuid4()
    return usuario


@pytest.fixture
def repos() -> dict[str, AsyncMock]:
    return {
        "peligro": AsyncMock(),
        "proceso": AsyncMock(),
        "evaluacion": AsyncMock(),
        "control": AsyncMock(),
        "solicitud": AsyncMock(),
    }


def _servicio(
    repos: dict[str, AsyncMock],
    proveedor: ProveedorModeloMemoria,
) -> ServicioAsistenciaRiesgo:
    repos["solicitud"].guardar.side_effect = lambda solicitud: solicitud
    return ServicioAsistenciaRiesgo(
        repositorio_peligro=repos["peligro"],
        repositorio_proceso=repos["proceso"],
        repositorio_evaluacion=repos["evaluacion"],
        repositorio_control=repos["control"],
        repositorio_solicitud=repos["solicitud"],
        proveedor_modelo=proveedor,
    )


async def test_should_sugerir_valoracion_sin_guardar_evaluacion(
    repos: dict[str, AsyncMock],
) -> None:
    proceso = ProcesoActividad.crear(uuid4(), "Soldadura", True)
    proceso.id = uuid4()
    peligro = Peligro.crear(proceso.id, "FISICO", "Ruido", "Hipoacusia")
    peligro.id = uuid4()
    repos["peligro"].buscar_por_id.return_value = peligro
    repos["proceso"].buscar_por_id.return_value = proceso

    resultado = await _servicio(repos, ProveedorModeloMemoria()).sugerir_valoracion(
        _usuario(), peligro.id
    )

    assert resultado.nivel_deficiencia == 6
    assert resultado.requiere_confirmacion is True
    assert not hasattr(resultado, "nivel_probabilidad")
    repos["evaluacion"].guardar.assert_not_called()
    repos["solicitud"].guardar.assert_awaited()


async def test_should_rechazar_nd_invalido_del_modelo(repos: dict[str, AsyncMock]) -> None:
    proceso = ProcesoActividad.crear(uuid4(), "Soldadura", True)
    proceso.id = uuid4()
    peligro = Peligro.crear(proceso.id, "FISICO", "Ruido")
    peligro.id = uuid4()
    repos["peligro"].buscar_por_id.return_value = peligro
    repos["proceso"].buscar_por_id.return_value = proceso
    proveedor = ProveedorModeloMemoria(
        '{"nivel_deficiencia": 7, "nivel_exposicion": 3, '
        '"nivel_consecuencia": 25, "justificacion": "x"}'
    )

    with pytest.raises(SugerenciaInvalidaError):
        await _servicio(repos, proveedor).sugerir_valoracion(_usuario(), peligro.id)

    repos["evaluacion"].guardar.assert_not_called()
    repos["solicitud"].guardar.assert_not_called()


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
        vigencias[parametro.id] = VigenciaParametro.crear(parametro.id, date(2026, 1, 1), valor)

    repo_parametro = AsyncMock()
    repo_parametro.buscar_por_codigo.side_effect = lambda codigo: parametros.get(codigo)
    repo_parametro.obtener_vigencia_activa.side_effect = lambda parametro_id, fecha: vigencias.get(
        parametro_id
    )
    proceso = ProcesoActividad.crear(uuid4(), "Soldadura", True)
    proceso.id = uuid4()
    peligro = Peligro.crear(proceso.id, "FISICO", "Ruido", "Hipoacusia")
    peligro.id = uuid4()
    repos["peligro"].buscar_por_id.return_value = peligro
    repos["proceso"].buscar_por_id.return_value = proceso
    repos["solicitud"].guardar.side_effect = lambda solicitud: solicitud
    proveedor = ProveedorModeloMemoria(
        '{"nivel_deficiencia": 5, "nivel_exposicion": 3, '
        '"nivel_consecuencia": 25, "justificacion": "vigencia nueva"}'
    )
    servicio = ServicioAsistenciaRiesgo(
        repositorio_peligro=repos["peligro"],
        repositorio_proceso=repos["proceso"],
        repositorio_evaluacion=repos["evaluacion"],
        repositorio_control=repos["control"],
        repositorio_solicitud=repos["solicitud"],
        proveedor_modelo=proveedor,
        repositorio_parametro=repo_parametro,
    )
    resultado = await servicio.sugerir_valoracion(_usuario(), peligro.id)
    assert resultado.nivel_deficiencia == 5


async def test_should_404_si_peligro_no_existe(repos: dict[str, AsyncMock]) -> None:
    repos["peligro"].buscar_por_id.return_value = None
    with pytest.raises(PeligroNoEncontradoError):
        await _servicio(repos, ProveedorModeloMemoria()).sugerir_valoracion(_usuario(), uuid4())


async def test_should_sugerir_controles_sin_insertar(repos: dict[str, AsyncMock]) -> None:
    proceso = ProcesoActividad.crear(uuid4(), "Soldadura", True)
    proceso.id = uuid4()
    peligro = Peligro.crear(proceso.id, "FISICO", "Ruido")
    peligro.id = uuid4()
    evaluacion = EvaluacionRiesgo.crear(peligro.id, 6, 3, 25)
    evaluacion.id = uuid4()
    repos["evaluacion"].buscar_por_id.return_value = evaluacion
    repos["peligro"].buscar_por_id.return_value = peligro
    repos["proceso"].buscar_por_id.return_value = proceso

    resultado = await _servicio(repos, ProveedorModeloMemoria()).sugerir_controles(
        _usuario(), evaluacion.id
    )

    assert resultado.requiere_confirmacion is True
    assert resultado.controles[0].tipo == "INGENIERIA"
    assert resultado.cita.norma == "Decreto 1072 de 2015"
    repos["control"].guardar.assert_not_called()
    repos["evaluacion"].guardar.assert_not_called()


async def test_should_rechazar_cita_inventada_en_controles(
    repos: dict[str, AsyncMock],
) -> None:
    proceso = ProcesoActividad.crear(uuid4(), "Soldadura", True)
    proceso.id = uuid4()
    peligro = Peligro.crear(proceso.id, "QUIMICO", "Solvente")
    peligro.id = uuid4()
    evaluacion = EvaluacionRiesgo.crear(peligro.id, 6, 3, 25)
    evaluacion.id = uuid4()
    repos["evaluacion"].buscar_por_id.return_value = evaluacion
    repos["peligro"].buscar_por_id.return_value = peligro
    repos["proceso"].buscar_por_id.return_value = proceso
    proveedor = ProveedorModeloMemoria(
        '{"controles": [{"tipo": "EPP", "descripcion": "Guantes"}], '
        '"cita": {"norma": "Ley inventada", "articulo": "1", "texto": "x"}}'
    )

    with pytest.raises(SugerenciaInvalidaError):
        await _servicio(repos, proveedor).sugerir_controles(_usuario(), evaluacion.id)

    repos["control"].guardar.assert_not_called()


async def test_should_404_si_evaluacion_no_existe(repos: dict[str, AsyncMock]) -> None:
    repos["evaluacion"].buscar_por_id.return_value = None
    with pytest.raises(EvaluacionNoEncontradaError):
        await _servicio(repos, ProveedorModeloMemoria()).sugerir_controles(_usuario(), uuid4())
