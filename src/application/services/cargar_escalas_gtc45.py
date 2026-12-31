"""Carga las escalas GTC 45 desde la vigencia activa o el respaldo de constantes."""

from datetime import UTC, date, datetime
from uuid import UUID

from src.domain.models.escalas_gtc45 import CODIGOS_GTC45, EscalasGtc45
from src.domain.repositories.repositorio_parametro_normativo import RepositorioParametroNormativo


async def cargar_escalas_gtc45(
    repositorio: RepositorioParametroNormativo | None,
    fecha: date | None = None,
    mapa_vigencias: dict[str, UUID] | None = None,
) -> EscalasGtc45:
    """Lee las cinco vigencias GTC 45. Si falta alguna, usa las constantes actuales."""
    if repositorio is None:
        return EscalasGtc45.desde_constantes()
    if mapa_vigencias:
        return await _desde_mapa(repositorio, mapa_vigencias)
    fecha_calculo = fecha or datetime.now(UTC).date()
    valores: dict[str, object] = {}
    for codigo in CODIGOS_GTC45:
        parametro = await repositorio.buscar_por_codigo(codigo)
        if parametro is None or parametro.id is None:
            return EscalasGtc45.desde_constantes()
        vigencia = await repositorio.obtener_vigencia_activa(parametro.id, fecha_calculo)
        if vigencia is None:
            return EscalasGtc45.desde_constantes()
        valores[codigo] = vigencia.valor
    return EscalasGtc45.desde_valores(valores)


async def _desde_mapa(
    repositorio: RepositorioParametroNormativo,
    mapa_vigencias: dict[str, UUID],
) -> EscalasGtc45:
    valores: dict[str, object] = {}
    for codigo in CODIGOS_GTC45:
        vigencia_id = mapa_vigencias.get(codigo)
        if vigencia_id is None:
            return EscalasGtc45.desde_constantes()
        vigencia = await repositorio.buscar_vigencia_por_id(vigencia_id)
        if vigencia is None:
            return EscalasGtc45.desde_constantes()
        valores[codigo] = vigencia.valor
    return EscalasGtc45.desde_valores(valores)
