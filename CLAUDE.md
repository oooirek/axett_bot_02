# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

- разговаривай на русском всегда

## Что это за проект

Telegram-бот технической поддержки магазина Axett на Wildberries. Написан на Python с использованием aiogram 3.x.

## Запуск

```bash
# Активировать виртуальное окружение
.venv\Scripts\activate       # Windows
source .venv/bin/activate    # Linux/Mac

# Запустить бота (из корня проекта)
python -m src.main
```

Зависимости устанавливаются из `requirements.txt`:
```bash
pip install -r requirements.txt
```

## Конфигурация

Бот читает `.env` (не в git) в корне проекта. Переменные:
```env
TELEGRAM_BOT_TOKEN=ВАШ_ТОКЕН
TELEGRAM_CHANNEL=ID_КАНАЛА
```

Настройки загружаются через `pydantic-settings` в `src/environ/`.

## Структура проекта

```
src/
├── main.py                        # Точка входа: Dispatcher, middleware, polling
├── bot.py                         # Инициализация Bot из настроек
├── environ/
│   ├── base.py                    # BASE_MODEL_CONFIG (путь к .env)
│   ├── settings.py                # settings = Settings()
│   └── configs/
│       └── telegram.py            # TelegramSettings (BOT_TOKEN, CHANNEL)
├── middlewares/
│   └── middleware.py              # AlbumMiddleware
├── router/
│   ├── root_router.py             # Корневой роутер, подключает bot_router
│   └── handlers/
│       ├── router.py              # Объединяет все суб-роутеры
│       ├── base/
│       │   └── handlers.py        # /start, menu callback, @router.errors
│       ├── video_instruction/
│       │   └── handlers.py
│       ├── cashback/
│       │   └── handlers.py
│       ├── report_problem/
│       │   └── handlers.py
│       └── support/
│           └── handlers.py
├── keyboards/
│   ├── main_keyboards.py          # menu, go_back, go_to_menu, create_keyboard
│   ├── video_instruction/keyboard.py  # class VideoInstructionKeyboard
│   ├── cashback/keyboard.py           # class CashbackKeyboard
│   ├── report_problem/keyboard.py     # class ReportProblemKeyboard
│   └── support/keyboard.py            # class SupportKeyboard
├── states/
│   ├── video_instruction/state.py     # VideoInstructionStates
│   ├── cashback/state.py              # CashbackStates
│   ├── report_problem/state.py        # ReportProblemStates
│   └── support/state.py               # AskToSupportStates
└── texts/
    ├── base.py                    # create_texts(), greet, go_to_profile_txt и др.
    ├── __init__.py                # реэкспортирует всё из base.py
    ├── video_instruction/text.py      # class VideoInstructionTexts
    ├── cashback/text.py               # class CashbackTexts
    ├── report_problem/text.py         # class ReportProblemTexts
    └── support/text.py                # class SupportTexts
images/                            # Примеры скриншотов для раздела кэшбэка
```

## Архитектура

- **`src/main.py`** — точка входа: создаёт `Dispatcher`, подключает `root_router`, регистрирует `AlbumMiddleware` и `ChatActionMiddleware`, запускает polling
- **`src/bot.py`** — создаёт экземпляр `Bot` с токеном из `settings`; импортируется в хендлерах и `main.py`
- **`src/environ/`** — конфигурация через `pydantic-settings`, читает `.env` файл
- **`src/middlewares/middleware.py`** — `AlbumMiddleware`: группирует сообщения медиа-альбома в одно событие с задержкой 0.2с, добавляя `data["album"]` со списком всех `Message` группы
- **`src/router/handlers/base/handlers.py`** — обрабатывает `/start`, callback `menu`, глобальный `@router.errors`
- **`src/router/handlers/router.py`** — включает все суб-роутеры в правильном порядке (base первым)

## Флоу разделов

### Видеоинструкция
Пользователь нажимает кнопку → меню заменяется сообщением со ссылкой на Telegram-канал.

### Кэшбэк
1. Меню заменяется инструкцией по отзыву → кнопка «Отзыв оставлен»
2. Медиагруппа с примерами + инструкция по скриншоту отзыва (`go_back`) → **ждём фото**
3. Фото получено → сразу медиагруппа с примерами покупки + инструкция (`go_back`) → **ждём фото**
4. Фото получено → запрос реквизитов (`go_back`) → **ждём текст**
5. Текст получен → «Отправить на рассмотрение / Назад»
6. Отправка скриншотов и реквизитов в канал

**go_back в кэшбэке:**
- `waiting_review_screenshot_state` → шаг 1 (инструкция по отзыву)
- `waiting_purchase_screenshot_state` → шаг 2 (медиагруппа отзыва + инструкция)
- `waiting_payment_data_state` → шаг 3 (медиагруппа покупки + инструкция)
- `waiting_confirmation_state` → шаг 4 (реквизиты)

При навигации назад ID медиагрупп и инструкций сохраняются в FSM (`review_media_ids`, `review_instruction_msg_id`, `purchase_media_ids`, `purchase_instruction_msg_id`, `payment_instruction_msg_id`) и удаляются через `_delete_by_ids`.

### Сообщить о проблеме
1. Меню заменяется вводным текстом → кнопка «Заполнить анкету»
2. Вводной текст заменяется запросом описания дефекта (`go_back`) → **ждём текст**
3. Запрос фото дефекта (`go_back`) → **ждём фото** (поддерживается AlbumMiddleware, макс. 3 фото)
4. Запрос видео дефекта (`go_back`) → **ждём видео**
5. Подтверждение → отправка анкеты в канал

**go_back в report_problem:**
- `waiting_text_state` → вводной текст с кнопкой «Заполнить анкету»
- `waiting_photo_state` → запрос описания дефекта
- `waiting_video_state` → запрос фото дефекта
- `confirm_problem_form_state` → запрос видео дефекта

ID инструкций сохраняются в FSM (`text_instruction_msg_id`, `photo_instruction_msg_id`, `video_instruction_msg_id`) и удаляются при возврате из сообщения об ошибке.

### Задать вопрос поддержке
1. Меню заменяется приглашением написать вопрос → **ждём текст**
2. «Отправить / Назад» (go_back через `edit_text`)
3. Отправка вопроса и ссылки на профиль в канал

## Паттерны aiogram 3.x в проекте

- `ParseMode.HTML` по умолчанию для всех сообщений (задан в `DefaultBotProperties`); для `edit_text` передаётся явно: `parse_mode="HTML"`
- FSM хранилище — `MemoryStorage` (не персистентное, сбрасывается при перезапуске)
- `ChatActionMiddleware` подключён глобально в `main.py`
- Медиа-альбомы обрабатываются через `AlbumMiddleware`: в хендлере доступен `album: list[Message] = None`
- Переходы между шагами используют `edit_text` (замена сообщения на месте), а не `answer` (новое сообщение); исключение — шаги после отправки пользователем медиа/текста
- При переходе назад через шаги с медиагруппами сначала удаляются старые сообщения через `_delete_by_ids`, затем отправляются новые
- При go_back из сообщения об ошибке проверяется `clbck.message.message_id != *_instruction_msg_id` — если разные, инструкция удаляется отдельно
- Все тексты хранятся в классах (`CashbackTexts`, `ReportProblemTexts` и т.д.) — менять тексты только там
- Все клавиатуры хранятся в классах (`CashbackKeyboard` и т.д.) как атрибуты класса
- `channel` берётся из `settings.TELEGRAM.CHANNEL`
- Для отправки в канал используется `asyncio.Lock` внутри каждого хендлера

## Развёртывание

Только через `docker compose` — см. `DEPLOY.md`. Запуск и обновление одной командой:

```bash
docker compose up -d --build
```

**Никогда не запускать `docker run` руками.** Именно так на старом сервере
появились два контейнера с одним токеном, и Telegram начал отдавать
`409 Conflict: terminated by other getUpdates request`. `container_name`
в `docker-compose.yml` делает дубликат невозможным.

Контейнер называется `axett_bot`, логи ограничены 10 МБ × 3 файла,
лимит памяти 512 МБ, `restart: unless-stopped`.

## Известные грабли (не сломать при правках)

- **`AlbumMiddleware` требует `try/finally`.** Без него падение хендлера навсегда
  оставляет медиагруппу в `album_data`, и словарь течёт до конца жизни процесса.
  Обработанные `media_group_id` помнятся `ttl` секунд, чтобы опоздавший кадр
  альбома не вызвал хендлер повторно.
- **Апдейты обрабатываются параллельно** (`handle_as_tasks=True`, изоляция событий
  отключена). Любой хендлер, отправляющий заявку, обязан идти через `SubmitGuard`,
  иначе двойной клик = две заявки в канал.
- **В send-хендлерах сначала отправка в канал, потом `edit_text` пользователю.**
  При обратном порядке падение `edit_text` (например «message is not modified»
  при двойном клике) отменяло отправку заявки — заявка терялась молча.
- **Для правки сообщений использовать `safe_edit_text`**, а не голый `edit_text`.
- **`delete_webhook` в `main.py` обёрнут в ретраи.** Голый вызов ронял процесс,
  если сеть на старте контейнера ещё не поднялась.
- **`MemoryStorage` не персистентный** — после рестарта состояния пользователей
  теряются, поэтому данные из FSM читать через `.get()`, а не через `[]`.
- **Деплой только через `docker compose up -d --build`** (см. `DEPLOY.md`).
  `docker run` руками создаёт второй контейнер с тем же токеном → `409 Conflict`.
