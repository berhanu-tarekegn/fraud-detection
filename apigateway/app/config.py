"""
Application configuration using pydantic-settings.
Loads configuration from environment variables and .env file.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    app_name: str = "Fraud Detection API Gateway"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Keycloak Configuration
    keycloak_url: str = "http://localhost:8080"
    keycloak_realm: str = "fraud-realm"
    keycloak_client_id: str = "fraud-gateway"
    keycloak_client_secret: Optional[str] = None
    keycloak_admin_username: Optional[str] = "admin"
    keycloak_admin_password: Optional[str] = "admin"
    
    # JWKS Configuration
    jwks_url: Optional[str] = None
    jwks_cache_ttl: int = 3600  # Cache JWKS keys for 1 hour
    
    # Orchestrator Service
    orchestrator_url: str = "http://localhost:8001"
    orchestrator_timeout: int = 30
    orchestrator_max_retries: int = 3
    orchestrator_retry_delay: float = 1.0
    
    # Logging
    log_level: str = "INFO"
    log_format: str = "json"
    
    # CORS
    cors_origins: list[str] = ["*"]
    cors_credentials: bool = True
    cors_methods: list[str] = ["*"]
    cors_headers: list[str] = ["*"]
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    @property
    def keycloak_issuer(self) -> str:
        """Get the Keycloak issuer URL."""
        return f"{self.keycloak_url}/realms/{self.keycloak_realm}"
    
    @property
    def keycloak_jwks_uri(self) -> str:
        """Get the JWKS URI for token validation."""
        if self.jwks_url:
            return self.jwks_url
        return f"{self.keycloak_issuer}/protocol/openid-connect/certs"
    
    @property
    def keycloak_token_endpoint(self) -> str:
        """Get the token endpoint for Keycloak."""
        return f"{self.keycloak_issuer}/protocol/openid-connect/token"
    
    @property
    def keycloak_userinfo_endpoint(self) -> str:
        """Get the userinfo endpoint for Keycloak."""
        return f"{self.keycloak_issuer}/protocol/openid-connect/userinfo"


# Global settings instance
settings = Settings()
