class SubmitGuard:
    """Защита от повторной отправки одной и той же заявки.

    aiogram обрабатывает апдейты параллельно (handle_as_tasks=True), а изоляция
    событий по умолчанию отключена. Поэтому двойной клик по «Отправить» даёт два
    одновременных хендлера: оба проходят фильтр состояния и оба шлют заявку в
    канал, а второй вдобавок может прочитать данные уже после state.clear()
    и упасть с KeyError.

    acquire() делает проверку и вставку без await, то есть атомарно для asyncio.
    """

    def __init__(self) -> None:
        self._busy: set[int] = set()

    def acquire(self, user_id: int) -> bool:
        if user_id in self._busy:
            return False
        self._busy.add(user_id)
        return True

    def release(self, user_id: int) -> None:
        self._busy.discard(user_id)
