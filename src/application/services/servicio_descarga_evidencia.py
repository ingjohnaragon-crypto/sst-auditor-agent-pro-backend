"""Emite y canjea enlaces de descarga de evidencias."""

from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from src.application.dto.respuesta_enlace_descarga import RespuestaEnlaceDescarga
from src.application.services.servicio_carga_evidencia import AlmacenEvidencias
from src.domain.exceptions.autenticacion import TokenInvalidoException
from src.domain.exceptions.autoevaluacion import AccesoDenegadoError
from src.domain.exceptions.evidencia import ArchivoNoDisponibleError, EvidenciaNoEncontradaError
from src.domain.models.acceso_evidencia import AccesoEvidencia, ResultadoAccesoEvidencia
from src.domain.models.codigos_permiso import EVIDENCIAS_DESCARGAR
from src.domain.models.evidencia import Evidencia
from src.domain.models.usuario import Usuario
from src.domain.repositories.repositorio_acceso_evidencia import RepositorioAccesoEvidencia
from src.domain.repositories.repositorio_evidencia import RepositorioEvidencia
from src.domain.repositories.repositorio_usuario import RepositorioUsuario
from src.domain.repositories.servicio_tokens import TIPO_TOKEN_DESCARGA, ServicioTokens


@dataclass(frozen=True)
class ArchivoAutorizado:
    """Binario autorizado para que el router lo transmita."""

    contenido: bytes
    tipo_mime: str
    nombre_archivo: str


class ServicioDescargaEvidencia:
    """Autoriza la descarga. Lee el binario del almacén (R2), no del disco local."""

    def __init__(
        self,
        repositorio_evidencia: RepositorioEvidencia,
        repositorio_usuario: RepositorioUsuario,
        repositorio_acceso: RepositorioAccesoEvidencia,
        servicio_tokens: ServicioTokens,
        almacen: AlmacenEvidencias,
        *,
        segundos_expiracion: int,
        prefijo_api: str,
    ) -> None:
        self._evidencias = repositorio_evidencia
        self._usuarios = repositorio_usuario
        self._accesos = repositorio_acceso
        self._tokens = servicio_tokens
        self._almacen = almacen
        self._segundos = segundos_expiracion
        self._prefijo = prefijo_api.rstrip("/")

    async def emitir_enlace(self, evidencia_id: UUID, usuario: Usuario) -> RespuestaEnlaceDescarga:
        """Firma un JWT `tipo=descarga` si el rol puede escribir y la evidencia está activa."""
        self._exigir_escritor(usuario)
        evidencia = await self._evidencia_activa(evidencia_id)
        if usuario.id is None or evidencia.id is None:
            raise TokenInvalidoException()
        token = self._tokens.emitir_token_descarga(usuario.id, evidencia.id, self._segundos)
        return RespuestaEnlaceDescarga(
            url=f"{self._prefijo}/descargas/evidencias?token={token}",
            expira_en_segundos=self._segundos,
        )

    async def canjear(self, token: str) -> ArchivoAutorizado:
        """Revalida el permiso de descarga y la evidencia, audita y lee el objeto."""
        claims = self._tokens.decodificar(token)
        if claims.get("tipo") != TIPO_TOKEN_DESCARGA:
            raise TokenInvalidoException()
        usuario_id = _uuid_claim(claims.get("sub"))
        evidencia_id = _uuid_claim(claims.get("evidencia_id"))
        usuario = await self._usuarios.buscar_por_id(usuario_id)
        if usuario is not None and usuario.id is not None:
            perfiles, permisos = await self._usuarios.obtener_acceso_sesion(usuario.id)
            usuario.asignar_acceso(perfiles, permisos)
        if usuario is None or not _puede_descargar(usuario):
            if usuario is not None:
                await self._auditar(evidencia_id, usuario_id, ResultadoAccesoEvidencia.DENEGADO)
            raise AccesoDenegadoError()
        evidencia = await self._evidencias.buscar_por_id(evidencia_id)
        if evidencia is None or not evidencia.activo:
            raise EvidenciaNoEncontradaError()
        try:
            contenido = self._almacen.leer(evidencia.ruta_almacenamiento)
        except FileNotFoundError:
            await self._auditar(
                evidencia_id, usuario_id, ResultadoAccesoEvidencia.ARCHIVO_NO_DISPONIBLE
            )
            raise ArchivoNoDisponibleError() from None
        await self._auditar(evidencia_id, usuario_id, ResultadoAccesoEvidencia.AUTORIZADO)
        return ArchivoAutorizado(
            contenido=contenido,
            tipo_mime=evidencia.tipo_mime,
            nombre_archivo=Path(evidencia.nombre_archivo).name,
        )

    def _exigir_escritor(self, usuario: Usuario) -> None:
        if not _puede_descargar(usuario):
            raise AccesoDenegadoError()

    async def _evidencia_activa(self, evidencia_id: UUID) -> Evidencia:
        evidencia = await self._evidencias.buscar_por_id(evidencia_id)
        if evidencia is None or not evidencia.activo:
            raise EvidenciaNoEncontradaError()
        return evidencia

    async def _auditar(
        self,
        evidencia_id: UUID,
        usuario_id: UUID,
        resultado: ResultadoAccesoEvidencia,
    ) -> None:
        await self._accesos.guardar(AccesoEvidencia.registrar(evidencia_id, usuario_id, resultado))


def _puede_descargar(usuario: Usuario) -> bool:
    return usuario.activo and usuario.tiene_permiso(EVIDENCIAS_DESCARGAR)


def _uuid_claim(valor: object) -> UUID:
    if not isinstance(valor, str):
        raise TokenInvalidoException()
    try:
        return UUID(valor)
    except ValueError as error:
        raise TokenInvalidoException() from error
