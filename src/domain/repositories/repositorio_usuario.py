"""Puerto del dominio: repositorio de usuarios (implementado en infraestructura)."""

from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.models.perfil import PerfilAsignado
from src.domain.models.usuario import Usuario


class RepositorioUsuario(ABC):
    """Contrato de persistencia de `Usuario` — devuelve entidades de dominio, nunca ORM."""

    @abstractmethod
    async def buscar_por_correo(self, correo: str) -> Usuario | None:
        """Busca un usuario por su correo (ya normalizado a minúsculas)."""

    @abstractmethod
    async def buscar_por_id(self, id: UUID) -> Usuario | None:
        """Busca un usuario por su identificador."""

    @abstractmethod
    async def guardar(self, usuario: Usuario) -> Usuario:
        """Persiste el usuario y devuelve la entidad con id y fechas asignados."""

    @abstractmethod
    async def existe_por_correo(self, correo: str) -> bool:
        """Indica si ya existe un usuario con el correo dado."""

    @abstractmethod
    async def listar(self) -> list[Usuario]:
        """Lista usuarios ordenados por nombre completo."""

    @abstractmethod
    async def reemplazar_perfiles(self, usuario_id: UUID, perfil_ids: list[UUID]) -> None:
        """Sustituye el conjunto de perfiles asignados al usuario."""

    @abstractmethod
    async def obtener_perfiles(self, usuario_id: UUID) -> list[PerfilAsignado]:
        """Devuelve los perfiles asignados al usuario."""

    @abstractmethod
    async def obtener_permisos_efectivos(self, usuario_id: UUID) -> frozenset[str]:
        """Devuelve la unión de permisos de todos los perfiles del usuario."""

    @abstractmethod
    async def obtener_acceso_sesion(
        self, usuario_id: UUID
    ) -> tuple[tuple[PerfilAsignado, ...], frozenset[str]]:
        """Carga perfiles y permisos vigentes del usuario en una sola consulta."""

    @abstractmethod
    async def contar_superadmins_activos(self) -> int:
        """Cuenta usuarios activos con el perfil SUPERADMIN."""

    @abstractmethod
    async def bloquear_superadmins_activos(self) -> list[UUID]:
        """Bloquea y devuelve los ids de superadministradores activos."""
