"""Entidad de dominio `VigenciaParametro` — intervalo de un parámetro normativo."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from src.domain.exceptions.parametricas import (
    DatosParametroInvalidosError,
    ValorParametroInvalidoError,
    VigenciaAbiertaDuplicadaError,
    VigenciaDesdeInvalidaError,
    VigenciaEnUsoError,
    VigenciaSolapadaError,
)


def intervalos_se_solapan(
    desde_a: date,
    hasta_a: date | None,
    desde_b: date,
    hasta_b: date | None,
) -> bool:
    """True si los intervalos cerrados se cruzan. `hasta` nula es vigencia abierta."""
    fin_a = hasta_a if hasta_a is not None else date.max
    fin_b = hasta_b if hasta_b is not None else date.max
    return desde_a <= fin_b and desde_b <= fin_a


def validar_conjunto_vigencias(
    existentes: list[VigenciaParametro],
    nueva: VigenciaParametro,
) -> None:
    """Rechaza solape o una segunda vigencia abierta del mismo parámetro."""
    if nueva.esta_abierta and any(item.esta_abierta for item in existentes):
        raise VigenciaAbiertaDuplicadaError()
    for existente in existentes:
        if intervalos_se_solapan(
            existente.vigencia_desde,
            existente.vigencia_hasta,
            nueva.vigencia_desde,
            nueva.vigencia_hasta,
        ):
            raise VigenciaSolapadaError()


@dataclass
class VigenciaParametro:
    """Valor de un parámetro vigente en un intervalo de fechas."""

    id: UUID | None
    parametro_id: UUID
    vigencia_desde: date
    vigencia_hasta: date | None
    valor: object
    publicada_por: UUID | None = None
    publicada_en: datetime = field(default_factory=lambda: datetime.now(UTC))
    usada: bool = False
    fecha_creacion: datetime = field(default_factory=lambda: datetime.now(UTC))
    fecha_actualizacion: datetime = field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def crear(
        cls,
        parametro_id: UUID,
        vigencia_desde: date,
        valor: object,
        vigencia_hasta: date | None = None,
        publicada_por: UUID | None = None,
    ) -> VigenciaParametro:
        """Factoría que valida intervalo y valor."""
        if valor is None:
            raise ValorParametroInvalidoError("El valor de la vigencia no puede ser nulo")
        if vigencia_hasta is not None and vigencia_hasta < vigencia_desde:
            raise DatosParametroInvalidosError(
                "La fecha de fin de vigencia no puede ser anterior a la de inicio"
            )
        return cls(
            id=None,
            parametro_id=parametro_id,
            vigencia_desde=vigencia_desde,
            vigencia_hasta=vigencia_hasta,
            valor=valor,
            publicada_por=publicada_por,
        )

    @property
    def esta_abierta(self) -> bool:
        return self.vigencia_hasta is None

    def cubre(self, fecha: date) -> bool:
        """True si la fecha cae dentro del intervalo, extremos incluidos."""
        if fecha < self.vigencia_desde:
            return False
        if self.vigencia_hasta is None:
            return True
        return fecha <= self.vigencia_hasta

    def marcar_usada(self) -> None:
        self.usada = True

    def actualizar_valor(self, valor: object) -> None:
        """Reemplaza el valor solo si la vigencia no ha sido usada."""
        if self.usada:
            raise VigenciaEnUsoError()
        if valor is None:
            raise ValorParametroInvalidoError("El valor de la vigencia no puede ser nulo")
        self.valor = valor
        self.fecha_actualizacion = datetime.now(UTC)

    def cerrar_para_publicar(self, vigencia_desde_nueva: date) -> None:
        """Cierra esta vigencia el día anterior al inicio de la siguiente."""
        if not self.esta_abierta:
            raise DatosParametroInvalidosError("Solo se puede cerrar una vigencia abierta")
        if vigencia_desde_nueva <= self.vigencia_desde:
            raise VigenciaDesdeInvalidaError()
        self.vigencia_hasta = vigencia_desde_nueva - timedelta(days=1)
        self.fecha_actualizacion = datetime.now(UTC)
