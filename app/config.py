from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str = (
        "postgresql+psycopg://acme:acme@localhost:5433/acme"
    )
    redis_url: str = (
        "redis://localhost:6379/0"
    )

    mcp_url: str = (
        "http://localhost:9000/mcp"
    )
    
    keycloak_issuer: str = (
        "http://localhost:8080/realms/acme"
    )

    keycloak_jwks_url: str = (
        "http://localhost:8080/realms/acme/"
        "protocol/openid-connect/certs"
    )
    keycloak_client_id: str = "acme-ui"
    
    openai_api_key: str
    openai_model: str = "gpt-4.1-mini"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()