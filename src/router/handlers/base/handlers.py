import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, ErrorEvent, Message

from src.keyboards.main_keyboards import menu
from src.texts.base import create_texts, greet, greet_on_weekend


bot_router = Router()


@bot_router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    user = msg.from_user
    await state.clear()

    moscow_time = datetime.now(ZoneInfo("Europe/Moscow"))
    greet_text = greet_on_weekend if moscow_time.weekday() >= 5 else greet

    message = await create_texts(user, greet_text)
    await msg.answer(text=message, reply_markup=menu)


@bot_router.callback_query(lambda c: c.data == "menu")
async def menu_handler(clbck: CallbackQuery, state: FSMContext):
    user = clbck.from_user
    await state.clear()
    moscow_time = datetime.now(ZoneInfo("Europe/Moscow"))
    greet_text = greet_on_weekend if moscow_time.weekday() >= 5 else greet

    message = await create_texts(user, greet_text)
    await clbck.message.answer(text=message, reply_markup=menu)


@bot_router.errors()
async def all_errors_handler(event: ErrorEvent):
    # exc_info обязателен: без него в логи попадает только текст исключения,
    # без traceback, и найти место падения на проде невозможно
    logging.error(
        "Необработанная ошибка на апдейте id=%s",
        getattr(event.update, "update_id", "?"),
        exc_info=event.exception,
    )
    return True