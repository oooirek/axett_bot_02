async def create_texts(user, text: str) -> str:
    if user and user.full_name:
        text = text.format(name=user.full_name, nickname=user.username)
    else:
        text = text.format(name="Пользователь", nickname=user.username)
    return text


greet = (
    "Здравствуйте, {name}, Это техподдержка магазина Axett⌚\n\n"
    "Режим работы поддержки:\nПН-ПТ: 9:00 - 18:00\nСБ-ВС: 12:00 - 13:00\n\n"
    "Выберите интересующий вас раздел 👇️"
)

greet_on_weekend = (
    "Здравствуйте, {name}, Это техподдержка магазина Axett⌚️\n\n"
    "Режим работы поддержки:\nПН-ПТ: 9:00 - 18:00\nСБ-ВС: 12:00 - 13:00\n\n"
    "В выходные отвечаем с задержкой, если не ответили сразу — обязательно вернёмся к вам в ближайший будний день.\n\n"
    "Выберите интересующий вас раздел 👇️"
)

go_to_profile_txt = "👤 Профиль {name}"

max_photo_count_warning_txt = (
    "Максимум можно отправить только 3 скриншота 📸\n"
    "Пожалуйста, попробуйте снова или вернитесь в начальное меню 🏠."
)
