from pydantic_settings import BaseSettings, SettingsConfigDict

from src.environ.base import BASE_MODEL_CONFIG


class TelegramSettings(BaseSettings):
    model_config = BASE_MODEL_CONFIG | SettingsConfigDict(env_prefix='TELEGRAM_')

    CHANNEL: int
    BOT_TOKEN: str
