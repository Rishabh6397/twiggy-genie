from pydantic import AliasChoices, Field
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
    # Load restaurants and dishes on start when the database has none (safe to leave on).
    auto_seed: bool = True
    # Orders above this total need an explicit second confirmation.
    high_value_threshold: int = 2000

    # Genie's LLM. Any OpenAI-compatible chat API with tool calling works (Gemini, Groq, OpenRouter...).
    # Without a key Genie falls back to the rule-based search assistant.
    llm_api_key: str | None = Field(default=None, validation_alias=AliasChoices("LLM_API_KEY", "GEMINI_API_KEY"))
    llm_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    llm_model: str = "gemini-3.8-flash"
    llm_price_input_per_m: float = 0.0  # rupees or dollars per million input tokens, only used for cost reports
    llm_price_output_per_m: float = 0.0
    agent_max_steps: int = 8

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", populate_by_name=True)

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
