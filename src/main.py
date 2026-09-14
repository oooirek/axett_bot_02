import asyncio
import logging

from aiogram import Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.chat_action import ChatActionMiddleware

from src.bot import bot
from src.middlewares.middleware import AlbumMiddleware
from src.router.root_router import root_router


async def _drop_webhook(attempts: int = 5, delay: float = 3.0) -> None:
    """Снимает вебхук, не роняя процесс.

    На старте контейнера сеть может быть ещё не поднята. Без ретраев любой
    сетевой сбой здесь обрывал main() и контейнер уходил в перезапуск —
    при том что сам поллинг умеет переживать обрывы связи сам.
    """
    for attempt in range(1, attempts + 1):
        try:
            await bot.delete_webhook(drop_pending_updates=True)
            return
        except Exception as e:
            logging.warning(
                "Не удалось снять вебхук (попытка %d из %d): %s: %s",
                attempt, attempts, type(e).__name__, e,
            )
            if attempt < attempts:
                await asyncio.sleep(delay)
    logging.error("Вебхук снять не удалось, запускаем поллинг как есть")


async def main():
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(root_router)
    dp.message.middleware(AlbumMiddleware())
    dp.message.middleware(ChatActionMiddleware())
    await _drop_webhook()
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    asyncio.run(main())
