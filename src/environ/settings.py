from pydantic import Field
from pydantic_settings import BaseSettings

from src.environ.base import BASE_MODEL_CONFIG
from src.environ.configs.telegram import TelegramSettings


class Settings(BaseSettings):
    model_config = BASE_MODEL_CONFIG

    TELEGRAM: TelegramSettings = Field(default_factory=TelegramSettings)


settings = Settings()