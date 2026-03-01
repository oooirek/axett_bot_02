from aiogram import Bot
from aiogram.client.bot import DefaultBotProperties
from aiogram.enums import ParseMode

from src.environ.settings import settings


bot = Bot(token=settings.TELEGRAM.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
