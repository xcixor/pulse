from functools import lru_cache
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    app_name: str = "Period Pulse API"
    environment: str = "development"
    debug: bool = True
    database_url: str = "sqlite:///./pulse.db"  # Placeholder; switch to Postgres later

    model_config = {
        "env_file": ".env",
        "case_sensitive": False,
    }

@lru_cache
def get_settings() -> Settings:
    return Settings()
