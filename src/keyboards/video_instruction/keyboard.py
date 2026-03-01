from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


class VideoInstructionKeyboard:
    main = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🖥️ Канал с инструкциями", url="https://t.me/eltimewb")],
        [InlineKeyboardButton(text="🏠 Вернуться в начальное меню", callback_data="menu")],
    ])
