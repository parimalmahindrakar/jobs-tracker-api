from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    opensearch_host: str = "localhost"
    opensearch_port: int = 9200
    opensearch_user: str | None = None
    opensearch_password: str | None = None
    opensearch_use_ssl: bool = True
    jwt_expire_minutes: int = 30
    jwt_secret: str = "thisissecretvalue"
    jwt_algorithm: str = "HS256"


settings = Settings()
