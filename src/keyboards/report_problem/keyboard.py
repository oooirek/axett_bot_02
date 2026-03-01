from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


class ReportProblemKeyboard:
    start_fill_form = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Заполнить анкету", callback_data="start_fill_form")],
        [InlineKeyboardButton(text="🏠 Вернуться в начальное меню", callback_data="menu")],
    ])

    send_problem_form = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✉️ Отправить анкету", callback_data="send_problem_form"),
            InlineKeyboardButton(text="⬅️ Вернуться назад", callback_data="go_back"),
        ],
        [InlineKeyboardButton(text="🏠 Вернуться в начальное меню", callback_data="menu")],
    ])
