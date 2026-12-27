# Telegram Expense Bot

Telegram-бот для учёта расходов: Python, aiogram 3, FastAPI и PostgreSQL.

## Возможности
- Добавление расхода сообщением, например «Кофе 300» или «Такси 1 000».
- Выбор категории через inline-кнопки.
- 10 начальных категорий и пользовательские категории.
- Статистика за текущий месяц и последние 10 расходов.
- Отдельные данные для каждого Telegram-пользователя.
- Webhook-режим для serverless-хостинга; состояние незавершённого ввода хранится в PostgreSQL.

## Переменные окружения

В Vercel → Project → Settings → Environment Variables добавьте:

- `BOT_TOKEN`: токен Telegram-бота. Если ранее публиковали/отправляли токен в чат, отзовите его через @BotFather и используйте новый.
- `DATABASE_URL`: строка подключения к PostgreSQL от вашего провайдера. Включите SSL, если этого требует провайдер.
- `TELEGRAM_WEBHOOK_SECRET`: случайная строка из латинских букв, цифр, дефиса и подчёркивания, длиной 32–64 символа.

Добавьте переменные для Production (и Preview, если нужно) и передеплойте проект после их создания.

## Развёртывание на Vercel

1. Импортируйте этот GitHub-репозиторий в Vercel.
2. Добавьте все три переменные окружения.
3. Подключите управляемую PostgreSQL-базу данных и скопируйте её connection string в `DATABASE_URL`.
4. Выполните Deploy.
5. Проверьте корневой адрес проекта: он должен вернуть JSON с `"ok": true`.
6. Зарегистрируйте webhook командой ниже.

Webhook регистрируется автоматически через Telegram Bot API, используя публичный адрес развернутого проекта:

```bash
BOT_TOKEN="..." TELEGRAM_WEBHOOK_SECRET="..." PUBLIC_BASE_URL="https://ВАШ-ПРОЕКТ.vercel.app" python scripts/set_webhook.py
```

Не добавляйте токен в GitHub или в исходный код. Запускайте команду в безопасной среде, где секреты не попадут в историю команд или логи.

## Важно

- Этот проект использует PostgreSQL; локальный SQLite-файл не подходит для serverless-функций Vercel.
- Telegram отправляет обновления на `/api/webhook`; запросы проверяются по заголовку `X-Telegram-Bot-Api-Secret-Token`.
- После смены домена Vercel повторно запустите `scripts/set_webhook.py`.
- Перед публичным использованием протестируйте добавление расходов, создание категории, отчёт и повторные webhook-запросы.

# Telegram Webinar Bot

Отдельный Telegram-бот для вебинара «Ошибки при построении отдела продаж» по ТЗ.
Python, aiogram 3, SQLite; работает в режиме long polling на том же Oracle Cloud VM.

## Возможности
- `/start` — приветствие с датой вебинара и кнопкой «Получить!».
- По кнопке бот регистрирует участника и присылает чек-лист «5 признаков неэффективного РОПа» и ссылку на эфир.
- Напоминания зарегистрированным участникам: за 24 часа, 3 часа, 1 час и 5 минут до старта.
  Фоновая задача проверяет очередь каждые 30 секунд. После перезапуска бота отправляется только самое свежее пропущенное напоминание, а не вся серия.
- Напоминания не отправляются, если начало вебинара уже наступило.

## Переменные окружения
- `WEBINAR_BOT_TOKEN`: токен отдельного бота от @BotFather (`/newbot`).
- `WEBINAR_DB_PATH`: путь к SQLite-файлу (по умолчанию `webinar.db`).
- `WEBINAR_START_AT`: начало вебинара в ISO 8601 с часовым поясом, например `2026-12-10T19:00:00+03:00` (МСК).
- `WEBINAR_LINK`: ссылка на трансляцию вебинара.
- `CHECKLIST_LINK`: ссылка на чек-лист. По умолчанию это PDF в этом публичном репозитории:
  `https://raw.githubusercontent.com/melnikovad74/telegram-expense-bot/main/webinar_assets/checklist.pdf`
  (сработает после мержа в `main`, участникам не нужен Google-аккаунт).

## Чек-лист и профиль бота
- Чек-лист подарка: `webinar_assets/checklist.pdf`, текстовый источник для правок — `webinar_assets/checklist.md`.
- Название и описания бота настраиваются автоматически скриптом `scripts/set_webinar_profile.py`
  (токен из `WEBINAR_BOT_TOKEN`, дата подставляется из `WEBINAR_START_AT`).
- В @BotFather достаточно создать бота командой `/newbot`. Аватар задаётся опционально:
  `/setuserpic` — файл `webinar_assets/avatar.png` (аватар недоступен через Bot API).
  Исходники картинок из ТЗ: `webinar_assets/avatar.png`, `webinar_assets/description.png`.

## Развёртывание на Oracle Cloud VPS
1. Установите базовый бот по `deploy/oracle/README.md`.
2. Выполните `chmod +x deploy/oracle/install_webinar.sh` и `sudo ./deploy/oracle/install_webinar.sh`.
3. Заполните `/etc/telegram-webinar-bot.env`: токен второго бота, актуальную дату `WEBINAR_START_AT` и `WEBINAR_LINK`.
   `CHECKLIST_LINK` уже предзаполнен.
4. Настройте название и описание бота:
   ```bash
   sudo bash -c 'set -a; source /etc/telegram-webinar-bot.env; set +a; \
     /opt/telegram-expense-bot/.venv/bin/python /opt/telegram-expense-bot/scripts/set_webinar_profile.py'
   ```
5. Запустите `sudo systemctl start telegram-webinar-bot`.
6. Проверьте логи: `sudo journalctl -u telegram-webinar-bot -n 50 --no-pager`.
7. Отправьте боту `/start` и нажмите «Получить!».

Локальный запуск: скопируйте `.env.example` в `.env`, заполните значения и выполните `python webinar_bot.py`.
