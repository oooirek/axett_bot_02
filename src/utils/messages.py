import logging
from typing import Any, Optional

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message


async def safe_edit_text(message: Message, text: str, **kwargs: Any) -> Optional[Message]:
    """edit_text, который не роняет хендлер.

    Телеграм отвечает ошибкой на попытку заменить сообщение тем же текстом
    ("message is not modified" — обычный двойной клик по кнопке) и на правку
    слишком старых или уже удалённых сообщений. Само по себе это не повод
    прерывать хендлер: из-за такого исключения дальше не выполнялась отправка
    заявки в канал, и заявка терялась.
    """
    try:
        return await message.edit_text(text=text, **kwargs)
    except TelegramBadRequest as e:
        logging.warning("Не удалось отредактировать сообщение %s: %s", message.message_id, e)
        return None


async def delete_by_ids(bot, chat_id: int, ids: list[int]) -> None:
    """Удаляет сообщения по id, игнорируя уже удалённые."""
    for msg_id in ids:
        try:
            await bot.delete_message(chat_id=chat_id, message_id=msg_id)
        except TelegramBadRequest:
            pass
