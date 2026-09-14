# Деплой ботов на сервер

Оба бота (`eltime_wb_bot` и `axett_bot`) разворачиваются одинаково: код едет
через **git**, запуск через **docker compose**. Каждый бот живёт в своей папке
и в своём контейнере, друг другу они не мешают.

> **Главное правило:** у одного токена бота может быть ровно ОДИН запущенный процесс.
> Два — и Telegram начнёт кидать `409 Conflict`, бот будет отвечать через раз.
> `docker compose` это гарантирует сам: он не умеет поднимать дубликат одного
> и того же сервиса. Поэтому **никогда не запускай `docker run` руками**.

---

## Часть 1. Подготовка сервера (один раз)

### 1.1 Базовые пакеты

```bash
ssh root@СЕРВЕР

apt update && apt upgrade -y
curl -fsSL https://get.docker.com | sh
timedatectl set-timezone Europe/Moscow
mkdir -p /opt/bots
```

Если после `apt upgrade` написано `*** System restart required ***` — перезагрузись
(`reboot`) до того, как поднимать ботов.

### 1.2 SSH-ключ для GitHub (один раз)

Репозитории приватные, поэтому серверу нужен доступ. Генерируем ключ:

```bash
ssh-keygen -t ed25519 -C "server" -f ~/.ssh/id_ed25519 -N ""
cat ~/.ssh/id_ed25519.pub
```

Копируем то, что вывелось (строка начинается с `ssh-ed25519`), и добавляем на GitHub:

**github.com → правый верхний угол → Settings → SSH and GPG keys → New SSH key**
Title: `сервер с ботами`, Key: вставить скопированное, → **Add SSH key**

Проверяем, что доступ есть:

```bash
ssh -T git@github.com
```

Должно ответить `Hi IlyasYusupov! You've successfully authenticated...`
(на вопрос `Are you sure you want to continue connecting?` ответить `yes`).

---

## Часть 2. Залить код на GitHub (с мака, один раз)

`axett_bot` уже на GitHub, для него достаточно:

```bash
cd ~/Documents/projects/axett_bot
git push
```

Для `eltime_wb_bot` репозитория ещё нет — создай его:

**github.com → New repository**
Repository name: `eltime_wb_bot`
Видимость: **Private**
Ничего не отмечать (ни README, ни .gitignore) → **Create repository**

Затем с мака:

```bash
cd ~/Documents/projects/eltime_wb_bot
git remote add origin https://github.com/IlyasYusupov/eltime_wb_bot.git
git push -u origin main
```

---

## Часть 3. Развернуть ботов на сервере

### 3.1 Погасить ботов на СТАРОМ сервере

Обязательно **до** запуска на новом, иначе два сервера с одним токеном дадут
тот же `409 Conflict`.

```bash
ssh root@СТАРЫЙ_IP
docker stop $(docker ps -q)
ps aux | grep "src.main" | grep -v grep     # должно быть ПУСТО
```

Старый сервер пока не удаляй — пусть постоит пару дней.

### 3.2 Склонировать репозитории

```bash
ssh root@НОВЫЙ_IP
cd /opt/bots

git clone git@github.com:IlyasYusupov/eltime_wb_bot.git
git clone git@github.com:IlyasYusupov/axett_bot.git
```

### 3.3 Создать `.env` для каждого бота

**Важно:** `.env` намеренно не хранится в git (иначе токены утекли бы в репозиторий).
Поэтому на сервере его нужно создать руками — один раз.

```bash
nano /opt/bots/eltime_wb_bot/.env
```

Вставить:
```env
TELEGRAM_BOT_TOKEN=токен_от_BotFather
TELEGRAM_CHANNEL=-1001234567890
```

Сохранить: `Ctrl+O`, `Enter`, выйти: `Ctrl+X`.

То же самое для второго бота:
```bash
nano /opt/bots/axett_bot/.env
```

> Токены можно достать со старого сервера:
> `docker inspect ИМЯ_КОНТЕЙНЕРА --format '{{json .Config.Env}}'`

### 3.4 Запустить

```bash
cd /opt/bots/eltime_wb_bot && docker compose up -d --build
cd /opt/bots/axett_bot     && docker compose up -d --build
```

Первая сборка — 1-2 минуты на каждого.

---

## Часть 4. Проверить

```bash
# оба контейнера должны быть Up
docker ps

# ровно ДВА процесса — по одному на бота
ps aux | grep "src.main" | grep -v grep

# логи
docker logs -f --tail 50 eltime_wb_bot
```

**Что должно быть в логах:**
```
INFO:aiogram.dispatcher:Run polling for bot @xxx
```

**Чего быть НЕ должно:**
```
ERROR ... TelegramConflictError: Conflict: terminated by other getUpdates request
```

Последняя проверка — написать боту `/start` в Telegram и пройти сценарий
до отправки заявки в канал.

---

## Обновление кода (потом, в обычной жизни)

**На маке** — отправить изменения:
```bash
cd ~/Documents/projects/eltime_wb_bot
git add -A
git commit -m "что изменил"
git push
```

**На сервере** — забрать и перезапустить:
```bash
cd /opt/bots/eltime_wb_bot
git pull
docker compose up -d --build
```

Всё. `up -d --build` сам пересоберёт образ, погасит старый контейнер и поднимет новый.
**Не надо** делать `docker run`, `docker stop`, `docker rm` — именно поэтому
дубликат контейнера больше не появится.

`.env` при `git pull` не трогается — он остаётся на сервере как есть.

Раз в пару месяцев можно почистить мусор от старых сборок:
```bash
docker image prune -f
```

---

## Шпаргалка

Все команды выполняются из папки бота (`cd /opt/bots/eltime_wb_bot`):

| Что нужно | Команда |
|---|---|
| Обновить из git и перезапустить | `git pull && docker compose up -d --build` |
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
ps aux | grep "src.main" | grep -v grep
docker ps -a --format 'table {{.ID}}\t{{.Names}}\t{{.Image}}\t{{.Status}}'
```

Если процессов больше, чем ботов — лишние контейнеры убить:
```bash
docker rm -f ИМЯ_ИЛИ_ID_ЛИШНЕГО
```

Если на этом сервере всё чисто — бот ещё жив на **старом** сервере. См. 3.1.

### `git clone` просит пароль или пишет `Permission denied (publickey)`

SSH-ключ не добавлен на GitHub или добавлен не тот. Повтори 1.2 и проверь
`ssh -T git@github.com`.

Убедись, что клонируешь по SSH-адресу (`git@github.com:...`), а не по HTTPS
(`https://github.com/...`) — по HTTPS приватный репозиторий будет просить пароль.

### Контейнер не стартует

```bash
docker compose logs --tail 50
```

Частые причины:
- нет `.env` → `ls -la /opt/bots/eltime_wb_bot/.env`, см. 3.3
- в `TELEGRAM_CHANNEL` не число → должно быть вида `-1001234567890`, без кавычек
- неверный токен → в логах будет `TelegramUnauthorizedError`

### Бот не шлёт заявки в канал

Бот должен быть **администратором** канала из `TELEGRAM_CHANNEL`.

### Кончилось место на диске

```bash
df -h
docker system prune -a -f
```

Логи ограничены в `docker-compose.yml` (10 МБ × 3 файла на бота), бесконечно
расти они больше не будут.

---

## Почему сделано именно так

Три вещи, которые ломали старый сервер, здесь закрыты:

1. **Дубликаты контейнеров.** Раньше деплоили через `docker run` без `docker rm`,
   накопилось два контейнера с одним токеном → вечный `409 Conflict`.
   `container_name` в compose делает это невозможным.
2. **Логи без лимита.** Раньше json-лог рос бесконечно. Теперь `max-size: 10m`.
3. **Битый systemd-юнит** (`venv` вместо `.venv`, `python main.py` вместо
   `python -m src.main`) удалён из обоих репозиториев, чтобы его случайно
   не установили и не получили третий инстанс.

Плюс `mem_limit: 512m` — если в боте потечёт память, упадёт и перезапустится
один контейнер, а не весь сервер.
