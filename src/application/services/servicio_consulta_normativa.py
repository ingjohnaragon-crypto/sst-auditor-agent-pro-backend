"""Consulta normativa autenticada. No escribe matriz ni diagnóstico."""

from __future__ import annotations

import json
import logging
import re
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

# strict=False admite saltos de línea literales dentro de las cadenas.
_DECODIFICADOR = json.JSONDecoder(strict=False)
_INICIO_CERCA = re.compile(r"^```[\w-]*[ \t]*")
_FIN_CERCA = re.compile(r"\s*```$")
_INICIO_OBJETO = re.compile(r'\{\s*"respuesta"\s*:\s*')
_OBJETO_MAL_FORMADO = re.compile(r'\{\s*"respuesta"\s*:\s*"(.*)"\s*\}', re.DOTALL)
_MENSAJE_SIN_RESPUESTA = "La consulta no obtuvo respuesta del modelo"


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
    """Devuelve solo el texto de la respuesta, sin cercas markdown ni envoltorio JSON."""
    texto = _FIN_CERCA.sub("", _INICIO_CERCA.sub("", crudo.strip())).strip()
    dato = _leer_objeto(texto)
    respuesta = texto if dato is None else _a_texto(dato.get("respuesta"))
    if not respuesta:
        raise SugerenciaInvalidaError(_MENSAJE_SIN_RESPUESTA)
    return respuesta


def _leer_objeto(texto: str) -> dict[str, object] | None:
    inicio = _INICIO_OBJETO.search(texto)
    posicion = 0 if texto.startswith("{") or inicio is None else inicio.start()
    try:
        dato, _ = _DECODIFICADOR.raw_decode(texto, posicion)
    except json.JSONDecodeError:
        mal_formado = _OBJETO_MAL_FORMADO.search(texto)
        if mal_formado is None:
            return None
        return {"respuesta": mal_formado.group(1).replace('\\"', '"')}
    return dato if isinstance(dato, dict) else None


def _a_texto(valor: object) -> str:
    if isinstance(valor, list):
        return "\n".join(f"- {item}" for item in map(str, valor) if item.strip())
    texto = str(valor or "").strip()
    if "\n" not in texto:
        # Algunos modelos escapan dos veces los saltos de línea.
        texto = texto.replace("\\n", "\n").strip()
    return texto
