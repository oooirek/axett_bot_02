import asyncio
import time
from typing import Any, Awaitable, Callable, Union

from aiogram import BaseMiddleware
from aiogram.types import Message


class AlbumMiddleware(BaseMiddleware):
    """Собирает медиагруппу в один вызов хендлера.

    Первое сообщение группы ждёт latency секунд, пока подтянутся остальные,
    и вызывает хендлер со списком всех сообщений группы в data["album"].
    Остальные сообщения группы хендлер не вызывают.
    """

    def __init__(self, latency: Union[int, float] = 0.2, ttl: Union[int, float] = 60.0):
        self.latency = latency
        self.ttl = ttl
        # не атрибут класса: у каждого инстанса своё состояние
        self.album_data: dict[str, list[Message]] = {}
        self._handled: dict[str, float] = {}

    def _forget_old(self) -> None:
        deadline = time.monotonic() - self.ttl
        for group_id in [g for g, ts in self._handled.items() if ts < deadline]:
            del self._handled[group_id]

    async def __call__(
            self,
            handler: Callable[[Message, dict[str, Any]], Awaitable[Any]],
            message: Message,
            data: dict[str, Any]
    ) -> Any:
        group_id = message.media_group_id
        if not group_id:
            return await handler(message, data)

        self._forget_old()

        # кадр группы, которую уже обработали — игнорируем, иначе будет дубль
        if group_id in self._handled:
            return None

        # не первый кадр группы — просто копим, хендлер вызовет первый
        if group_id in self.album_data:
            self.album_data[group_id].append(message)
            return None

        self.album_data[group_id] = [message]
        try:
            await asyncio.sleep(self.latency)
            data["album"] = self.album_data[group_id]
            return await handler(message, data)
        finally:
            # finally обязателен: без него падение хендлера навсегда оставляет
            # группу в album_data, и словарь растёт до конца жизни процесса
            self._handled[group_id] = time.monotonic()
            self.album_data.pop(group_id, None)
