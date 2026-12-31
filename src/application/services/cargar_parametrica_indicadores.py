"""Carga factor y sentidos de indicadores desde la vigencia o el respaldo."""

from datetime import UTC, date, datetime
from uuid import UUID

from src.domain.models.parametricas_indicadores import CODIGOS_INDICADORES, ParametricaIndicadores
from src.domain.repositories.repositorio_parametro_normativo import RepositorioParametroNormativo


async def cargar_parametrica_indicadores(
    repositorio: RepositorioParametroNormativo | None,
    fecha: date | None = None,
    mapa_vigencias: dict[str, UUID] | None = None,
) -> ParametricaIndicadores:
    """Lee las dos vigencias de indicadores. Si falta alguna, usa 240000 y ambos sentidos."""
    respaldo = ParametricaIndicadores.desde_constantes()
    if repositorio is None:
        return respaldo
    if mapa_vigencias:
        return await _desde_mapa(repositorio, mapa_vigencias, respaldo)
    fecha_calculo = fecha or datetime.now(UTC).date()
    valores: dict[str, object] = {}
    for codigo in CODIGOS_INDICADORES:
        parametro = await repositorio.buscar_por_codigo(codigo)
        if parametro is None or parametro.id is None:
            return respaldo
        vigencia = await repositorio.obtener_vigencia_activa(parametro.id, fecha_calculo)
        if vigencia is None:
            return respaldo
        valores[codigo] = vigencia.valor
    return ParametricaIndicadores.desde_valores(valores)


async def _desde_mapa(
    repositorio: RepositorioParametroNormativo,
    mapa_vigencias: dict[str, UUID],
    respaldo: ParametricaIndicadores,
) -> ParametricaIndicadores:
    valores: dict[str, object] = {}
    for codigo in CODIGOS_INDICADORES:
        vigencia_id = mapa_vigencias.get(codigo)
        if vigencia_id is None:
            return respaldo
        vigencia = await repositorio.buscar_vigencia_por_id(vigencia_id)
        if vigencia is None:
            return respaldo
        valores[codigo] = vigencia.valor
    return ParametricaIndicadores.desde_valores(valores)
