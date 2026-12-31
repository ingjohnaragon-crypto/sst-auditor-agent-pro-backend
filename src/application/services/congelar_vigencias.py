"""Captura, marca y describe el mapa de vigencias usado en un cálculo."""

from datetime import date
from uuid import UUID

from src.application.dto.respuesta_vigencia_congelada import RespuestaVigenciaCongelada
from src.domain.repositories.repositorio_parametro_normativo import RepositorioParametroNormativo

MapaVigencias = dict[str, UUID]


async def capturar_mapa_vigencias(
    repositorio: RepositorioParametroNormativo | None,
    codigos: tuple[str, ...],
    fecha: date,
) -> MapaVigencias:
    """Devuelve `{codigo: vigencia_id}` de la vigencia activa. Vacío si falta alguna fila."""
    if repositorio is None:
        return {}
    mapa: MapaVigencias = {}
    for codigo in codigos:
        parametro = await repositorio.buscar_por_codigo(codigo)
        if parametro is None or parametro.id is None:
            return {}
        vigencia = await repositorio.obtener_vigencia_activa(parametro.id, fecha)
        if vigencia is None or vigencia.id is None:
            return {}
        mapa[codigo] = vigencia.id
    return mapa


async def marcar_usos(
    repositorio: RepositorioParametroNormativo | None,
    mapa: MapaVigencias,
) -> None:
    """Marca cada vigencia del mapa como usada."""
    if repositorio is None:
        return
    for vigencia_id in mapa.values():
        await repositorio.marcar_uso(vigencia_id)


async def detalle_vigencias(
    repositorio: RepositorioParametroNormativo | None,
    mapa: MapaVigencias | None,
) -> list[RespuestaVigenciaCongelada]:
    """Resuelve fechas de cada vigencia del mapa. Omite ids que ya no existan."""
    if repositorio is None or not mapa:
        return []
    detalle: list[RespuestaVigenciaCongelada] = []
    for codigo, vigencia_id in mapa.items():
        vigencia = await repositorio.buscar_vigencia_por_id(vigencia_id)
        if vigencia is None or vigencia.id is None:
            continue
        detalle.append(
            RespuestaVigenciaCongelada(
                codigo=codigo,
                vigencia_id=vigencia.id,
                vigencia_desde=vigencia.vigencia_desde,
                vigencia_hasta=vigencia.vigencia_hasta,
            )
        )
    return detalle
