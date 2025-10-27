"""Application configuration"""
import os
from typing import ClassVar, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment"""

    # Database configuration (can be loaded from environment or use defaults)
    POSTGRES_USER: Optional[str] = os.getenv("POSTGRES_USER", "postgres")
    POSTGRES_PASSWORD: Optional[str] = os.getenv(
        "POSTGRES_PASSWORD", "Nigielove_21")
    POSTGRES_DB: Optional[str] = os.getenv("POSTGRES_DB", "fraud_db")
    POSTGRES_HOST: Optional[str] = os.getenv("POSTGRES_HOST", "localhost")
    POSTGRES_PORT: Optional[str] = os.getenv("POSTGRES_PORT", "5432")

    # Application settings
    APP_NAME: str = "fraud-backend"
    API_PREFIX: str = "/api"
    API_KEY: str = os.getenv(
        "API_KEY", "1863402205ef0cba93cef8ea2c472d1ee5ac316248488cc40d7977f5adff6d9d")
    DEFAULT_TIMEZONE: str = "Africa/Addis_Ababa"
    PROVIDER_DEFAULT_TIMEOUT_MS: int = 1500
    PROVIDER_DEFAULT_RETRY_COUNT: int = 1
    PROVIDER_DEFAULT_RATE_LIMIT_RPS: int = 10

    # Keycloak settings for JWT validation / admin operations
    KEYCLOAK_URL: str = os.getenv("KEYCLOAK_URL", "http://keycloak:8080")
    KEYCLOAK_REALM: str = os.getenv("KEYCLOAK_REALM", "fraud-realm")
    KEYCLOAK_CLIENT_ID: str = os.getenv("KEYCLOAK_CLIENT_ID", "fraud-gateway")
    KEYCLOAK_CLIENT_SECRET: Optional[str] = os.getenv("KEYCLOAK_CLIENT_SECRET")
    KEYCLOAK_ADMIN_USERNAME: Optional[str] = os.getenv(
        "KEYCLOAK_ADMIN_USERNAME", "admin")
    KEYCLOAK_ADMIN_PASSWORD: Optional[str] = os.getenv(
        "KEYCLOAK_ADMIN_PASSWORD", "admin")
    JWKS_CACHE_TTL: int = int(os.getenv("JWKS_CACHE_TTL", "3600"))

    # DATABASE_URL can be overridden directly from environment
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", "postgresql+psycopg2://postgres:Nigielove_21@localhost:5432/fraud_db")

    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        case_sensitive=True,
        extra="ignore"
    )

    def model_post_init(self, __context) -> None:
        """Build DATABASE_URL from components if not explicitly set"""
        if self.DATABASE_URL == "postgresql+psycopg2://postgres:Nigielove_21@localhost:5432/fraud_db":
            # Construct from individual components
            self.DATABASE_URL = (
                f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
                f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
            )

    @property
    def keycloak_issuer(self) -> str:
        """Return Keycloak issuer URL."""
        return f"{self.KEYCLOAK_URL.rstrip('/')}/realms/{self.KEYCLOAK_REALM}"

    @property
    def keycloak_token_endpoint(self) -> str:
        """Return token endpoint."""
        return f"{self.keycloak_issuer}/protocol/openid-connect/token"

    @property
    def keycloak_jwks_uri(self) -> str:
        """Return JWKS URI."""
        return f"{self.keycloak_issuer}/protocol/openid-connect/certs"

    @property
    def keycloak_userinfo_endpoint(self) -> str:
        """Return userinfo endpoint."""
        return f"{self.keycloak_issuer}/protocol/openid-connect/userinfo"


settings = Settings()
