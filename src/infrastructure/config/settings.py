"""Configuración tipada de la aplicación vía Pydantic Settings."""

from functools import lru_cache

from pydantic import ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LONGITUD_MINIMA_JWT_SECRETO = 32
ALGORITMO_JWT_PERMITIDO = "HS256"


class Settings(BaseSettings):
    """Variables de entorno tipadas de la aplicación."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "SST Auditor Agent Pro"
    app_version: str = "0.1.0"
    api_prefix: str = "/api/v1"
    log_level: str = "INFO"
    # Vía entorno se sobreescribe con un JSON array: ORIGENES_CORS='["http://localhost:4200"]'
    origenes_cors: list[str] = ["http://localhost:4200"]

    # Persistencia — sin default: la URL real solo llega por entorno (fail-fast).
    url_base_datos: str

    # Pool de conexión a la base de datos — defaults conservadores para una instancia.
    bd_pool_tamano: int = 5
    bd_pool_max_extra: int = 10
    bd_pool_pre_ping: bool = True
    bd_pool_reciclar_segundos: int = 1800
    bd_echo_sql: bool = False

    # JWT — el secreto es obligatorio y solo llega por entorno; nunca se versiona.
    jwt_secreto: str
    jwt_algoritmo: str = ALGORITMO_JWT_PERMITIDO
    jwt_minutos_expiracion_acceso: int = 30
    jwt_dias_expiracion_refresco: int = 7
    almacenamiento_local_raiz: str | None = None
    descarga_segundos_expiracion: int = 300

    # Cloudflare R2 — opcionales; si falta alguna, no se construye AlmacenR2.
    r2_account_id: str | None = None
    r2_access_key_id: str | None = None
    r2_secret_access_key: str | None = None
    r2_bucket: str | None = None
    r2_endpoint: str | None = None

    # Proveedor del modelo — opcionales; si falta alguna, las sugerencias responden 503.
    modelo_api_key: str | None = None
    modelo_base_url: str | None = None
    modelo_nombre: str | None = None

    @property
    def r2_configurado(self) -> bool:
        """True solo si las cinco variables R2 tienen texto no vacío."""
        return all(
            valor is not None and valor.strip()
            for valor in (
                self.r2_account_id,
                self.r2_access_key_id,
                self.r2_secret_access_key,
                self.r2_bucket,
                self.r2_endpoint,
            )
        )

    @property
    def modelo_configurado(self) -> bool:
        """True solo si clave, URL y nombre del modelo tienen texto no vacío."""
        return all(
            valor is not None and valor.strip()
            for valor in (
                self.modelo_api_key,
                self.modelo_base_url,
                self.modelo_nombre,
            )
        )

    @field_validator("bd_pool_tamano", "bd_pool_reciclar_segundos")
    @classmethod
    def validar_pool_positivo(cls, valor: int, info: ValidationInfo) -> int:
        """Exige valores estrictamente positivos para el pool (fail-fast al arranque)."""
        if valor < 1:
            variable = (info.field_name or "").upper()
            raise ValueError(f"{variable} debe ser un entero positivo (recibido: {valor})")
        return valor

    @field_validator("bd_pool_max_extra")
    @classmethod
    def validar_pool_no_negativo(cls, valor: int) -> int:
        """El desborde máximo del pool admite cero, pero nunca valores negativos."""
        if valor < 0:
            raise ValueError(f"BD_POOL_MAX_EXTRA no puede ser negativo (recibido: {valor})")
        return valor

    @field_validator("jwt_secreto")
    @classmethod
    def validar_longitud_jwt_secreto(cls, valor: str) -> str:
        """Exige un secreto de firma con entropía mínima razonable (≥ 32 caracteres)."""
        if len(valor) < LONGITUD_MINIMA_JWT_SECRETO:
            raise ValueError(
                f"JWT_SECRETO debe tener al menos {LONGITUD_MINIMA_JWT_SECRETO} caracteres"
            )
        return valor

    @field_validator("descarga_segundos_expiracion")
    @classmethod
    def validar_ttl_descarga(cls, valor: int) -> int:
        """El enlace de descarga vive entre 1 y 900 segundos."""
        if valor < 1 or valor > 900:
            raise ValueError(
                f"DESCARGA_SEGUNDOS_EXPIRACION debe estar entre 1 y 900 (recibido: {valor})"
            )
        return valor

    @field_validator(
        "almacenamiento_local_raiz",
        "r2_account_id",
        "r2_access_key_id",
        "r2_secret_access_key",
        "r2_bucket",
        "r2_endpoint",
        "modelo_api_key",
        "modelo_base_url",
        "modelo_nombre",
    )
    @classmethod
    def vacio_es_ausente(cls, valor: str | None) -> str | None:
        """Cadena vacía equivale a variable ausente (disco o R2)."""
        if valor is None or not valor.strip():
            return None
        return valor

    @field_validator("jwt_algoritmo")
    @classmethod
    def validar_algoritmo_jwt(cls, valor: str) -> str:
        """Solo HS256 está soportado (alineado con TokensJWT.encode/decode)."""
        if valor != ALGORITMO_JWT_PERMITIDO:
            raise ValueError(
                f"JWT_ALGORITMO debe ser '{ALGORITMO_JWT_PERMITIDO}' (recibido: '{valor}')"
            )
        return valor


@lru_cache
def get_settings() -> Settings:
    """Devuelve una instancia cacheada de `Settings` para inyección de dependencias."""
    return Settings()  # type: ignore[call-arg]
