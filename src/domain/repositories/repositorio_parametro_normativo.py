"""Puerto del dominio: persistencia de parámetros normativos y vigencias."""

from abc import ABC, abstractmethod
from datetime import date
from uuid import UUID

from src.domain.models.parametro_normativo import ParametroNormativo
from src.domain.models.vigencia_parametro import VigenciaParametro


class RepositorioParametroNormativo(ABC):
    """Contrato de persistencia de `ParametroNormativo` y `VigenciaParametro`."""

    @abstractmethod
    async def guardar_parametro(self, parametro: ParametroNormativo) -> ParametroNormativo:
        """Persiste el parámetro. El código es único."""

    @abstractmethod
    async def buscar_por_id(self, id: UUID) -> ParametroNormativo | None:
        """Busca un parámetro por identificador."""

    @abstractmethod
    async def buscar_por_codigo(self, codigo: str) -> ParametroNormativo | None:
        """Busca un parámetro por código."""

    @abstractmethod
    async def listar(self) -> list[ParametroNormativo]:
        """Lista todos los parámetros, ordenados por norma y código."""

    @abstractmethod
    async def listar_por_norma(self, norma_origen: str) -> list[ParametroNormativo]:
        """Lista parámetros de una norma, ordenados por código."""

    @abstractmethod
    async def obtener_vigencia_activa(
        self, parametro_id: UUID, fecha: date
    ) -> VigenciaParametro | None:
        """Devuelve la vigencia que cubre la fecha, si existe."""

    @abstractmethod
    async def listar_historial(self, parametro_id: UUID) -> list[VigenciaParametro]:
        """Lista las vigencias del parámetro ordenadas por fecha de inicio."""

    @abstractmethod
    async def buscar_vigencia_por_id(self, vigencia_id: UUID) -> VigenciaParametro | None:
        """Busca una vigencia por identificador."""

    @abstractmethod
    async def publicar(self, parametro_id: UUID, vigencia: VigenciaParametro) -> VigenciaParametro:
        """Publica una vigencia abierta y cierra la anterior, con bloqueo de filas."""

    @abstractmethod
    async def actualizar_valor(self, vigencia_id: UUID, valor: object) -> VigenciaParametro:
        """Actualiza el valor si la vigencia no está en uso."""

    @abstractmethod
    async def marcar_uso(self, vigencia_id: UUID) -> None:
        """Marca la vigencia como usada por una evaluación o un período."""

    @abstractmethod
    async def esta_usada(self, vigencia_id: UUID) -> bool:
        """True si la vigencia ya fue usada."""

    @abstractmethod
    async def contar_impacto(self, codigo: str, vigencia_id: UUID) -> tuple[int, int, int]:
        """Cuenta autoevaluaciones, evaluaciones y períodos que conservan esa vigencia."""
