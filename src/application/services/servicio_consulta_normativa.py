"""Consulta normativa autenticada. No escribe matriz ni diagnóstico."""

from __future__ import annotations

import json
import logging
from uuid import UUID

from src.application.dto.asistencia_riesgo import (
    RespuestaConsultaNormativa,
    SolicitudConsultaNormativa,
)
from src.application.services.prompts_asistencia import INSTRUCCION_CONSULTA
from src.domain.exceptions.asistencia_riesgo import SugerenciaInvalidaError
from src.domain.exceptions.autoevaluacion import EmpresaNoEncontradaError
from src.domain.models.consulta_normativa import AVISO_CONSULTA_NORMATIVA, ConsultaNormativa
from src.domain.models.usuario import Usuario
from src.domain.ports.proveedor_modelo import ProveedorModelo
from src.domain.repositories.repositorio_consulta_normativa import RepositorioConsultaNormativa
from src.domain.repositories.repositorio_empresa import RepositorioEmpresa

logger = logging.getLogger(__name__)


class ServicioConsultaNormativa:
    """Responde sobre Decreto 1072 y Resolución 0312 y persiste la conversación."""

    def __init__(
        self,
        repositorio_empresa: RepositorioEmpresa,
        repositorio_consulta: RepositorioConsultaNormativa,
        proveedor_modelo: ProveedorModelo,
    ) -> None:
        self._empresas = repositorio_empresa
        self._consultas = repositorio_consulta
        self._proveedor = proveedor_modelo

    async def consultar(
        self,
        usuario: Usuario,
        empresa_id: UUID,
        solicitud: SolicitudConsultaNormativa,
    ) -> RespuestaConsultaNormativa:
        if await self._empresas.buscar_por_id(empresa_id) is None:
            raise EmpresaNoEncontradaError()
        if usuario.id is None:
            raise EmpresaNoEncontradaError("El usuario autenticado no tiene identificador")

        logger.info(
            "Consulta normativa usuario_id=%s empresa_id=%s",
            usuario.id,
            empresa_id,
        )
        crudo = await self._proveedor.completar(INSTRUCCION_CONSULTA, solicitud.pregunta)
        respuesta = _extraer_respuesta(crudo)
        await self._consultas.guardar(
            ConsultaNormativa.crear(
                usuario_id=usuario.id,
                empresa_id=empresa_id,
                pregunta=solicitud.pregunta,
                respuesta=respuesta,
            )
        )
        return RespuestaConsultaNormativa(
            respuesta=respuesta,
            aviso=AVISO_CONSULTA_NORMATIVA,
        )


def _extraer_respuesta(crudo: str) -> str:
    texto = crudo.strip()
    if not texto:
        raise SugerenciaInvalidaError("La consulta no obtuvo respuesta del modelo")
    try:
        dato = json.loads(texto)
    except json.JSONDecodeError:
        return texto
    if isinstance(dato, dict):
        respuesta = str(dato.get("respuesta") or "").strip()
        if not respuesta:
            raise SugerenciaInvalidaError("La consulta no obtuvo respuesta del modelo")
        return respuesta
    return texto
