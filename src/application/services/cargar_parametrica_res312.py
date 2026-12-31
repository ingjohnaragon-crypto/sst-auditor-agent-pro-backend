"""Carga pesos, perfiles y umbrales 0312 desde la vigencia o el respaldo."""

from datetime import UTC, date, datetime
from uuid import UUID

from src.application.services.cargar_mapa_perfil_estandares import (
    cargar_mapa_perfil_estandares,
)
from src.domain.models.parametricas_res312 import CODIGOS_RES312, ParametricaRes312
from src.domain.models.perfil_estandares import MapaPerfilEstandares
from src.domain.repositories.repositorio_parametro_normativo import RepositorioParametroNormativo


async def cargar_parametrica_res312(
    repositorio: RepositorioParametroNormativo | None,
    fecha: date | None = None,
    mapa_respaldo: MapaPerfilEstandares | None = None,
    mapa_vigencias: dict[str, UUID] | None = None,
) -> ParametricaRes312:
    """Lee las tres vigencias RES312. Si falta alguna, usa el respaldo actual."""
    respaldo = ParametricaRes312.desde_respaldo(mapa_respaldo or cargar_mapa_perfil_estandares())
    if repositorio is None:
        return respaldo
    if mapa_vigencias:
        return await _desde_mapa(repositorio, mapa_vigencias, respaldo)
    fecha_calculo = fecha or datetime.now(UTC).date()
    valores: dict[str, object] = {}
    for codigo in CODIGOS_RES312:
        parametro = await repositorio.buscar_por_codigo(codigo)
        if parametro is None or parametro.id is None:
            return respaldo
        vigencia = await repositorio.obtener_vigencia_activa(parametro.id, fecha_calculo)
        if vigencia is None:
            return respaldo
        valores[codigo] = vigencia.valor
    return ParametricaRes312.desde_valores(valores)


async def _desde_mapa(
    repositorio: RepositorioParametroNormativo,
    mapa_vigencias: dict[str, UUID],
    respaldo: ParametricaRes312,
) -> ParametricaRes312:
    valores: dict[str, object] = {}
    for codigo in CODIGOS_RES312:
        vigencia_id = mapa_vigencias.get(codigo)
        if vigencia_id is None:
            return respaldo
        vigencia = await repositorio.buscar_vigencia_por_id(vigencia_id)
        if vigencia is None:
            return respaldo
        valores[codigo] = vigencia.valor
    return ParametricaRes312.desde_valores(valores)
