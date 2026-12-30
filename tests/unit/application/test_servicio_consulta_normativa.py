"""Consulta normativa: persiste conversación y no toca la matriz."""

from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from src.application.dto.asistencia_riesgo import SolicitudConsultaNormativa
from src.application.services.servicio_consulta_normativa import ServicioConsultaNormativa
from src.domain.exceptions.asistencia_riesgo import SugerenciaInvalidaError
from src.domain.exceptions.autoevaluacion import EmpresaNoEncontradaError
from src.domain.models.consulta_normativa import AVISO_CONSULTA_NORMATIVA
from src.domain.models.empresa import Empresa
from src.domain.models.usuario import RolUsuario, Usuario
from src.infrastructure.modelo.proveedor_modelo_memoria import ProveedorModeloMemoria


def _usuario() -> Usuario:
    usuario = Usuario.crear(
        nombre_completo="Consulta",
        correo="consulta@empresa.com",
        hash_contrasena="hash",
        rol=RolUsuario.CONSULTA,
    )
    usuario.id = uuid4()
    return usuario


async def test_should_persistir_consulta_con_usuario_y_empresa() -> None:
    empresas = AsyncMock()
    consultas = AsyncMock()
    consultas.guardar.side_effect = lambda consulta: consulta
    empresa = Empresa.crear(
        razon_social="Acme",
        nit="900111222-3",
        actividad_economica="Servicios",
        nivel_riesgo_arl="I",
        numero_trabajadores=10,
    )
    empresa.id = uuid4()
    empresas.buscar_por_id.return_value = empresa
    servicio = ServicioConsultaNormativa(empresas, consultas, ProveedorModeloMemoria())

    resultado = await servicio.consultar(
        _usuario(),
        empresa.id,
        SolicitudConsultaNormativa(pregunta="¿Qué exige el Decreto 1072?"),
    )

    assert "Decreto 1072" in resultado.respuesta
    assert resultado.aviso == AVISO_CONSULTA_NORMATIVA
    consultas.guardar.assert_awaited()
    guardada = consultas.guardar.await_args.args[0]
    assert guardada.empresa_id == empresa.id
    assert guardada.pregunta.startswith("¿Qué exige")


def _servicio_con(crudo: str) -> tuple[ServicioConsultaNormativa, AsyncMock]:
    consultas = AsyncMock()
    servicio = ServicioConsultaNormativa(AsyncMock(), consultas, ProveedorModeloMemoria(crudo))
    return servicio, consultas


@pytest.mark.parametrize(
    ("crudo", "esperado"),
    [
        ('```json\n{"respuesta": "Texto limpio."}\n```', "Texto limpio."),
        ('```JSON {"respuesta": "Texto limpio."} ```', "Texto limpio."),
        ('Aquí va:\n```json\n{"respuesta": "Texto limpio."}\n```', "Texto limpio."),
        ('{"respuesta": "Uno.\n\n1. Dos."}', "Uno.\n\n1. Dos."),
        ('{"respuesta": "Uno.\\\\nDos."}', "Uno.\nDos."),
        ('{"respuesta": ["Planear", "Hacer"]}', "- Planear\n- Hacer"),
        ('{"respuesta": "El ciclo "PHVA" aplica."}', 'El ciclo "PHVA" aplica.'),
        ("Respuesta en texto plano.", "Respuesta en texto plano."),
        ("```\nRespuesta en texto plano.\n```", "Respuesta en texto plano."),
        ("1072", "1072"),
    ],
)
async def test_should_extraer_solo_el_texto_de_la_respuesta(crudo: str, esperado: str) -> None:
    servicio, consultas = _servicio_con(crudo)

    resultado = await servicio.consultar(
        _usuario(), uuid4(), SolicitudConsultaNormativa(pregunta="¿Qué exige?")
    )

    assert resultado.respuesta == esperado
    assert consultas.guardar.await_args.args[0].respuesta == esperado


@pytest.mark.parametrize("crudo", ["   ", '```json\n{"respuesta": ""}\n```', '{"otra": "x"}'])
async def test_should_rechazar_respuesta_vacia(crudo: str) -> None:
    servicio, consultas = _servicio_con(crudo)

    with pytest.raises(SugerenciaInvalidaError):
        await servicio.consultar(
            _usuario(), uuid4(), SolicitudConsultaNormativa(pregunta="¿Qué exige?")
        )
    consultas.guardar.assert_not_awaited()


async def test_should_404_si_empresa_no_existe() -> None:
    empresas = AsyncMock()
    empresas.buscar_por_id.return_value = None
    servicio = ServicioConsultaNormativa(empresas, AsyncMock(), ProveedorModeloMemoria())
    with pytest.raises(EmpresaNoEncontradaError):
        await servicio.consultar(
            _usuario(),
            uuid4(),
            SolicitudConsultaNormativa(pregunta="hola"),
        )
