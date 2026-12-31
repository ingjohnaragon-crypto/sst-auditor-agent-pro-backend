"""Puerto del dominio: catálogo de funcionalidades y permisos."""

from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.models.funcionalidad import Funcionalidad
from src.domain.models.permiso import Permiso


class RepositorioPermiso(ABC):
    """Contrato de persistencia del catálogo de accesos."""

    @abstractmethod
    async def guardar_funcionalidad(self, funcionalidad: Funcionalidad) -> Funcionalidad:
        """Persiste o actualiza una funcionalidad por código."""

    @abstractmethod
    async def listar_funcionalidades(self) -> list[Funcionalidad]:
        """Lista funcionalidades ordenadas por `orden` y código."""

    @abstractmethod
    async def buscar_funcionalidad_por_codigo(self, codigo: str) -> Funcionalidad | None:
        """Busca una funcionalidad por su código estable."""

    @abstractmethod
    async def guardar(self, permiso: Permiso) -> Permiso:
        """Persiste o actualiza un permiso por código."""

    @abstractmethod
    async def listar(self) -> list[Permiso]:
        """Lista todos los permisos del catálogo."""

    @abstractmethod
    async def buscar_por_codigo(self, codigo: str) -> Permiso | None:
        """Busca un permiso por código."""

    @abstractmethod
    async def buscar_por_id(self, id: UUID) -> Permiso | None:
        """Busca un permiso por identificador."""
