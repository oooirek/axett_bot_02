from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


class SupportKeyboard:
    send_to_support = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✉️ Отправить на рассмотрение", callback_data="send_to_support"),
            InlineKeyboardButton(text="⬅️ Вернуться назад", callback_data="go_back"),
        ],
        [InlineKeyboardButton(text="🏠 Вернуться в начальное меню", callback_data="menu")],
    ])
