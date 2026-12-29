"""Consulta normativa: persiste conversación y no toca la matriz."""

from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from src.application.dto.asistencia_riesgo import SolicitudConsultaNormativa
from src.application.services.servicio_consulta_normativa import ServicioConsultaNormativa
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
