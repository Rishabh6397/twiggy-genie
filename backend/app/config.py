from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    jwt_secret: str
    jwt_expire_days: int = 7
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Order simulator: 1 simulated minute lasts 60 * sim_time_scale real seconds.
    # 0.1 means a 30-minute delivery finishes in about 3 real minutes (good for demos).
    sim_time_scale: float = 0.1
    # How long an order preview (confirmation id) stays valid.
    confirmation_ttl_seconds: int = 600
    # Orders above this total need an explicit second confirmation.
    high_value_threshold: int = 2000

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
