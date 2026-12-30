"""Puerto del dominio: persistencia de perfiles."""

from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.models.perfil import Perfil


class RepositorioPerfil(ABC):
    """Contrato de persistencia de `Perfil`."""

    @abstractmethod
    async def guardar(self, perfil: Perfil) -> Perfil:
        """Persiste el perfil y sus permisos."""

    @abstractmethod
    async def buscar_por_id(self, id: UUID) -> Perfil | None:
        """Busca un perfil por identificador, con sus permisos."""

    @abstractmethod
    async def buscar_por_codigo(self, codigo: str) -> Perfil | None:
        """Busca un perfil por código."""

    @abstractmethod
    async def buscar_por_nombre(self, nombre: str) -> Perfil | None:
        """Busca un perfil por nombre, sin distinguir mayúsculas."""

    @abstractmethod
    async def listar(self) -> list[Perfil]:
        """Lista perfiles ordenados por nombre."""

    @abstractmethod
    async def borrar(self, id: UUID) -> None:
        """Elimina el perfil y sus vínculos de permisos."""

    @abstractmethod
    async def contar_usuarios(self, perfil_id: UUID) -> int:
        """Cuenta usuarios asignados al perfil."""
