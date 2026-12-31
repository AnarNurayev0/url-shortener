from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str
    base_url: str
    ip_hash_secret: str
    geoip_db_path: str | None = None
    redis_url: str
    trust_proxy: bool = False
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    allow_registration: bool = True

settings = Settings()