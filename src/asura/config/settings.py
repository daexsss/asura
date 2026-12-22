from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # LLM Configuration
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""
    llm_model: str = "gpt-4"
    llm_temperature: float = 0.7

    # Weather API
    caiyun_api_token: str = ""

    # Location
    default_latitude: float = 39.9042
    default_longitude: float = 116.4074
    default_coordinate_system: str = "GCJ02"
    default_timezone: str = "Asia/Shanghai"

    # Environment
    environment: str = "development"
    use_mock_providers: bool = True

    # Event Configuration
    weather_refresh_interval: int = 600  # 10 minutes
    event_cooldown_seconds: int = 1800  # 30 minutes

    # Database
    database_path: str = "data/asura.db"

    @property
    def project_root(self) -> Path:
        return Path(__file__).parent.parent.parent.parent

    @property
    def config_dir(self) -> Path:
        return self.project_root / "src" / "asura" / "config"


settings = Settings()
