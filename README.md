# Axett Bot


Telegram-бот технической поддержки магазина **Axett** на Wildberries.

## Возможности

- Видеоинструкция к товару
- Получение кэшбэка за отзыв (с отправкой скриншотов и реквизитов)
- Сообщить о проблеме с товаром (фото + видео дефекта)
- Задать вопрос поддержке

## Требования

- Docker

## Настройка

Создайте файл `.env` в корне проекта:

```env
TELEGRAM_BOT_TOKEN=ВАШ_ТОКЕН
TELEGRAM_CHANNEL=ID_КАНАЛА
```

> `TELEGRAM_CHANNEL` — числовой ID канала, куда бот будет отправлять заявки (например `-1001234567890`)

## Запуск через Docker

**Сборка образа:**
```bash
docker build -t axett_bot .
```

**Запуск контейнера:**
```bash
docker run -d --name axett_bot --env-file .env -e TZ=Europe/Moscow --restart always axett_bot
```

**Остановка:**
```bash
docker stop axett_bot
```

**Перезапуск после обновления кода:**
```bash
docker stop axett_bot
docker rm axett_bot
docker build -t axett_bot .
docker run -d --name axett_bot --env-file .env -e TZ=Europe/Moscow --restart always axett_bot
```

**Просмотр логов:**
```bash
docker logs -f axett_bot
```

## Структура проекта

```
src/
├── main.py                    # Точка входа
├── bot.py                     # Инициализация бота
├── environ/                   # Конфигурация (pydantic-settings)
├── middlewares/               # AlbumMiddleware
├── router/
│   └── handlers/
│       ├── base/              # /start, меню
│       ├── video_instruction/ # Видеоинструкция
│       ├── cashback/          # Кэшбэк за отзыв
│       ├── report_problem/    # Сообщить о проблеме
│       └── support/           # Вопрос поддержке
├── keyboards/                 # Клавиатуры
├── states/                    # FSM-состояния
└── texts/                     # Тексты сообщений
images/                        # Примеры скриншотов для кэшбэка
```

## Стек

- Python 3.12
- aiogram 3.x
- pydantic-settings
