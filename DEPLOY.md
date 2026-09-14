# Деплой ботов на сервер

Оба бота (`eltime_wb_bot` и `axett_bot`) разворачиваются одинаково — через `docker compose`.
Каждый бот живёт в своей папке и в своём контейнере. Они друг другу не мешают.

> **Главное правило:** у одного токена бота может быть ровно ОДИН запущенный процесс.
> Два — и Telegram начнёт кидать `409 Conflict`, бот будет отвечать через раз.
> `docker compose` это гарантирует сам: он не умеет поднимать дубликат одного и того же сервиса.
> Поэтому **никогда не запускай `docker run` руками** — только команды из этой инструкции.

---

## Шаг 1. Подготовить новый сервер (один раз)

Заходим по SSH под root:

```bash
ssh root@НОВЫЙ_IP
```

Ставим Docker:

```bash
apt update && apt upgrade -y
curl -fsSL https://get.docker.com | sh
docker --version && docker compose version
```

Ставим московское время на сам сервер:

```bash
timedatectl set-timezone Europe/Moscow
```

Создаём папку под ботов:

```bash
mkdir -p /opt/bots
```

---

## Шаг 2. Залить код (со своего мака)

В каждом проекте локально должен лежать актуальный `.env`. Проверь:

```bash
cat ~/Documents/projects/eltime_wb_bot/.env
cat ~/Documents/projects/axett_bot/.env
```

Если `.env` нет — создай по образцу `.env.example`:

```env
TELEGRAM_BOT_TOKEN=токен_от_BotFather
TELEGRAM_CHANNEL=-1001234567890
```

Заливаем оба проекта (команды выполняются **на маке**, не на сервере):

```bash
cd ~/Documents/projects

rsync -av --delete \
  --exclude '.git' --exclude '.venv' --exclude '__pycache__' --exclude '.DS_Store' \
  eltime_wb_bot/ root@НОВЫЙ_IP:/opt/bots/eltime_wb_bot/

rsync -av --delete \
  --exclude '.git' --exclude '.venv' --exclude '__pycache__' --exclude '.DS_Store' \
  axett_bot/ root@НОВЫЙ_IP:/opt/bots/axett_bot/
```

`rsync` по умолчанию НЕ исключает `.env` — он уедет на сервер, так и надо.

---

## Шаг 3. Погасить ботов на СТАРОМ сервере

Это обязательно сделать **до** запуска на новом, иначе получишь тот же `409 Conflict`
(два сервера с одним токеном — та же самая проблема).

```bash
ssh root@СТАРЫЙ_IP

# посмотреть что вообще крутится
docker ps -a

# погасить всё
docker stop $(docker ps -q)

# убедиться, что ни одного питон-процесса бота не осталось
ps aux | grep "src.main" | grep -v grep     # должно быть ПУСТО
```

Старый сервер пока не удаляй — пусть постоит пару дней на всякий случай.

---

## Шаг 4. Запустить на новом сервере

```bash
ssh root@НОВЫЙ_IP

cd /opt/bots/eltime_wb_bot && docker compose up -d --build
cd /opt/bots/axett_bot     && docker compose up -d --build
```

Первая сборка — 1-2 минуты на каждого.

---

## Шаг 5. Проверить

```bash
# оба контейнера должны быть Up
docker ps

# ровно ДВА процесса — по одному на бота
ps aux | grep "src.main" | grep -v grep

# логи
docker logs -f --tail 50 eltime_wb_bot
docker logs -f --tail 50 axett_bot
```

**Что должно быть в логах:**
```
INFO:aiogram.dispatcher:Start polling
INFO:aiogram.dispatcher:Run polling for bot @xxx
```

**Чего быть НЕ должно:**
```
ERROR ... TelegramConflictError: Conflict: terminated by other getUpdates request
```
Если видишь `TelegramConflictError` — значит где-то живёт второй процесс с тем же токеном.
Смотри раздел «Если что-то пошло не так».

Последняя проверка — написать боту `/start` в Telegram и пройти сценарий до отправки в канал.

---

## Обновление кода (потом, в обычной жизни)

На маке:
```bash
cd ~/Documents/projects
rsync -av --delete --exclude '.git' --exclude '.venv' --exclude '__pycache__' --exclude '.DS_Store' \
  eltime_wb_bot/ root@НОВЫЙ_IP:/opt/bots/eltime_wb_bot/
```

На сервере:
```bash
cd /opt/bots/eltime_wb_bot
docker compose up -d --build
```

`up -d --build` сам пересоберёт образ, погасит старый контейнер и поднимет новый.
**Не надо** делать `docker run`, `docker stop`, `docker rm` — compose всё делает сам
и именно поэтому дубликат не появится.

Раз в пару месяцев можно почистить мусор от старых сборок:
```bash
docker image prune -f
```

---

## Шпаргалка по командам

Все команды выполняются из папки бота (`cd /opt/bots/eltime_wb_bot`):

| Что нужно | Команда |
|---|---|
| Запустить / обновить | `docker compose up -d --build` |
| Остановить | `docker compose down` |
| Перезапустить | `docker compose restart` |
| Логи (живые) | `docker compose logs -f --tail 100` |
| Статус | `docker compose ps` |
| Сколько ест памяти | `docker stats --no-stream` |

---

## Если что-то пошло не так

### Бот отвечает через раз, в логах `TelegramConflictError`

Где-то запущен второй процесс с тем же токеном. Ищем:

```bash
# все процессы бота на этом сервере
ps aux | grep "src.main" | grep -v grep

# все контейнеры, включая остановленные и с чужими именами
docker ps -a --format 'table {{.ID}}\t{{.Names}}\t{{.Image}}\t{{.Status}}'
```

Если процессов больше, чем ботов — лишние контейнеры убить:
```bash
docker rm -f ИМЯ_ИЛИ_ID_ЛИШНЕГО
```

Если на этом сервере всё чисто — значит бот ещё жив на **старом** сервере
или у кого-то запущен локально. Проверь шаг 3.

### Контейнер не стартует

```bash
docker compose logs --tail 50
```

Частые причины:
- нет `.env` или он пустой → `ls -la /opt/bots/eltime_wb_bot/.env`
- в `TELEGRAM_CHANNEL` не число → должно быть вида `-1001234567890`, без кавычек
- неверный токен → в логах будет `TelegramUnauthorizedError`

### Бот не шлёт заявки в канал

Бот должен быть **администратором** канала из `TELEGRAM_CHANNEL`.

### Кончилось место на диске

```bash
df -h
docker system prune -a -f     # снесёт неиспользуемые образы
```

Логи ограничены в `docker-compose.yml` (10 МБ × 3 файла на бота), так что
бесконечно расти они больше не будут.

---

## Почему сделано именно так

Три вещи, которые ломали прошлый сервер, здесь закрыты:

1. **Дубликаты контейнеров.** Раньше деплой делали через `docker run` без `docker rm`,
   и накопилось два контейнера с одним токеном → вечный `409 Conflict`.
   `container_name` в compose делает это невозможным.
2. **Логи без лимита.** Раньше json-лог рос бесконечно. Теперь `max-size: 10m`, `max-file: 3`.
3. **Битый systemd-юнит** (`venv` вместо `.venv`, `python main.py` вместо `python -m src.main`)
   удалён из обоих репозиториев, чтобы его случайно не установили и не получили третий инстанс.

Плюс: `mem_limit: 512m` — если в боте когда-нибудь потечёт память, упадёт и перезапустится
один контейнер, а не весь сервер.
