from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


class CashbackKeyboard:
    # Шаг 1: Отзыв оставлен
    review_left = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Отзыв оставлен", callback_data="review_left")],
        [InlineKeyboardButton(text="🏠 Вернуться в начальное меню", callback_data="menu")],
    ])

    # Шаг 2/3: Подтверждение скриншота (после отправки фото)
    photo_confirm = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Продолжить", callback_data="photo_confirm"),
            InlineKeyboardButton(text="⬅️ Отправить другое фото", callback_data="go_back"),
        ],
        [InlineKeyboardButton(text="🏠 Вернуться в начальное меню", callback_data="menu")],
    ])

    # Шаг 4: Отправка на рассмотрение (после ввода реквизитов)
    send_to_review = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✉️ Отправить на рассмотрение", callback_data="send_to_review"),
            InlineKeyboardButton(text="⬅️ Вернуться назад", callback_data="go_back"),
        ],
        [InlineKeyboardButton(text="🏠 Вернуться в начальное меню", callback_data="menu")],
    ])
