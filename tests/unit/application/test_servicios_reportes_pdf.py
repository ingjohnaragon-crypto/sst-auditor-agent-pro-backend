"""Pruebas unitarias de los servicios de reportes PDF."""

from datetime import UTC, date, datetime
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from src.application.dto.matriz_riesgo import RespuestaMatrizRiesgos
from src.application.dto.respuesta_autoevaluacion import RespuestaAutoevaluacion
from src.application.dto.respuesta_calificacion_estandar import (
    RespuestaCalificacionEstandar,
)
from src.application.dto.respuesta_cumplimiento_phva import (
    RespuestaCumplimientoFasePHVA,
    RespuestaCumplimientoPHVA,
)
from src.application.dto.respuesta_empresa import RespuestaEmpresa
from src.application.dto.respuesta_estandar_minimo import RespuestaEstandarMinimo
from src.application.services.servicio_acta_copasst import ServicioActaCopasst
from src.application.services.servicio_reporte_ejecutivo import ServicioReporteEjecutivo
from src.application.services.servicio_reporte_evaluacion_inicial import (
    ServicioReporteEvaluacionInicial,
)
from src.domain.exceptions.reporte_pdf import AutoevaluacionNoFinalizadaError


def _empresa() -> RespuestaEmpresa:
    ahora = datetime.now(UTC)
    return RespuestaEmpresa(
        id=uuid4(),
        razon_social="Empresa Demo SA",
        nit="900111222-3",
        actividad_economica="Consultoría",
        nivel_riesgo_arl="III",
        numero_trabajadores=10,
        fecha_creacion=ahora,
        fecha_actualizacion=ahora,
    )


def _auto(
    *,
    empresa_id,
    puntaje: Decimal | None,
    requiere_plan: bool = False,
) -> RespuestaAutoevaluacion:
    ahora = datetime.now(UTC)
    estandar_id = uuid4()
    return RespuestaAutoevaluacion(
        id=uuid4(),
        empresa_id=empresa_id,
        usuario_id=uuid4(),
        fecha=date(2026, 7, 1),
        puntaje_total=puntaje,
        requiere_plan_mejora=requiere_plan,
        calificaciones=[
            RespuestaCalificacionEstandar(
                id=uuid4(),
                estandar_id=estandar_id,
                resultado="CUMPLE",
                puntaje=Decimal("10"),
            )
        ]
        if puntaje is not None
        else [],
        fecha_creacion=ahora,
        fecha_actualizacion=ahora,
    )


@pytest.mark.asyncio
async def test_evaluacion_inicial_rechaza_borrador() -> None:
    empresa = _empresa()
    auto = _auto(empresa_id=empresa.id, puntaje=None)
    servicio_auto = AsyncMock()
    servicio_auto.obtener = AsyncMock(return_value=auto)
    servicio_emp = AsyncMock()
    servicio = ServicioReporteEvaluacionInicial(servicio_auto, servicio_emp)

    with pytest.raises(AutoevaluacionNoFinalizadaError):
        await servicio.generar(auto.id)
    servicio_emp.obtener.assert_not_called()


@pytest.mark.asyncio
async def test_evaluacion_inicial_usa_puntaje_persistido() -> None:
    empresa = _empresa()
    auto = _auto(empresa_id=empresa.id, puntaje=Decimal("85.00"))
    estandar = RespuestaEstandarMinimo(
        id=auto.calificaciones[0].estandar_id,
        ciclo_phva="PLANEAR",
        numeral="1.1.1",
        descripcion="Recursos",
        valor_porcentual=Decimal("10"),
    )
    cumplimiento = RespuestaCumplimientoPHVA(
        autoevaluacion_id=auto.id,
        empresa_id=empresa.id,
        perfil="TABLA_7",
        puntaje_total=Decimal("85.00"),
        umbral_plan_mejora=Decimal("85"),
        requiere_plan_mejora=False,
        finalizada=True,
        fases=[
            RespuestaCumplimientoFasePHVA(
                ciclo_phva="PLANEAR",
                peso_maximo=Decimal("25"),
                puntaje_obtenido=Decimal("25"),
                porcentaje_cumplimiento=Decimal("100"),
                brecha=Decimal("0"),
            )
        ],
    )
    servicio_auto = AsyncMock()
    servicio_auto.obtener = AsyncMock(return_value=auto)
    servicio_auto.obtener_cumplimiento_phva = AsyncMock(return_value=cumplimiento)
    servicio_auto.listar_estandares = AsyncMock(return_value=[estandar])
    servicio_emp = AsyncMock()
    servicio_emp.obtener = AsyncMock(return_value=empresa)
    servicio = ServicioReporteEvaluacionInicial(servicio_auto, servicio_emp)

    archivo = await servicio.generar(auto.id)

    assert archivo.contenido.startswith(b"%PDF")
    assert archivo.nombre_archivo == "evaluacion-inicial-empresa-demo-sa-20260701.pdf"
    assert len(archivo.contenido) > 200


@pytest.mark.asyncio
async def test_reporte_ejecutivo_sin_peligros() -> None:
    empresa = _empresa()
    matriz = RespuestaMatrizRiesgos(empresa_id=empresa.id, procesos=[])
    servicio_emp = AsyncMock()
    servicio_emp.obtener = AsyncMock(return_value=empresa)
    servicio_auto = AsyncMock()
    servicio_auto.listar_por_empresa = AsyncMock(return_value=[])
    servicio_matriz = AsyncMock()
    servicio_matriz.obtener_matriz = AsyncMock(return_value=matriz)
    servicio = ServicioReporteEjecutivo(servicio_emp, servicio_auto, servicio_matriz)

    archivo = await servicio.generar(empresa.id)

    assert archivo.contenido.startswith(b"%PDF")
    assert archivo.nombre_archivo.startswith("reporte-ejecutivo-")
    servicio_auto.obtener.assert_not_called()


@pytest.mark.asyncio
async def test_acta_copasst_sin_nombres_inventados() -> None:
    empresa = _empresa()
    servicio_emp = AsyncMock()
    servicio_emp.obtener = AsyncMock(return_value=empresa)
    servicio = ServicioActaCopasst(servicio_emp)

    archivo = await servicio.generar(empresa.id)

    assert archivo.contenido.startswith(b"%PDF")
    assert archivo.nombre_archivo.startswith("acta-copasst-empresa-demo-sa-")
    assert len(archivo.contenido) > 200
    # No se inyectan nombres de personas en la plantilla
    assert b"Juan Perez" not in archivo.contenido
