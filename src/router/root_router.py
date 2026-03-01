from aiogram import Router

from src.router.handlers.router import bot_router


root_router = Router()
root_router.include_routers(bot_router)