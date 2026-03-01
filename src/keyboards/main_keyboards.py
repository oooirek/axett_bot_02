from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


menu = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="📖 Получить инструкцию к часам", callback_data="get_video_instruction")],
    [InlineKeyboardButton(text="💰 Получить кэшбэк за отзыв", callback_data="get_cashback")],
    [InlineKeyboardButton(text="🔎 Сообщить о проблеме с товаром", callback_data="report_problem")],
    [InlineKeyboardButton(text="💬 Задать вопрос поддержке", callback_data="ask_to_support")],
])

go_back = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="⬅️ Вернуться назад", callback_data="go_back")],
    [InlineKeyboardButton(text="🏠 Вернуться в начальное меню", callback_data="menu")],
])

go_to_menu = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🏠 Вернуться в начальное меню", callback_data="menu")],
])


async def create_keyboard(user):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Перейти к пользователю", url=str(user.url))]
    ])
    return keyboard
