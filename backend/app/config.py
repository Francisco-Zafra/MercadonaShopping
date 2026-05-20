from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./local.db"
    mercadona_base_url: str = "https://tienda.mercadona.es/api"
    cache_ttl_categories: int = 21600
    cache_ttl_products: int = 3600
    cors_origins: list[str] = ["http://localhost:5173"]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
