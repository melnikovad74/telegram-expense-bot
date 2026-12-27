"""Set the webinar bot profile (name and descriptions) via Telegram Bot API.

Usage on the server after filling /etc/telegram-webinar-bot.env:
  sudo bash -c 'set -a; source /etc/telegram-webinar-bot.env; set +a; \
    /opt/telegram-expense-bot/.venv/bin/python \
    /opt/telegram-expense-bot/scripts/set_webinar_profile.py'

The avatar is not available via Bot API: set it manually in BotFather
with /setuserpic using webinar_assets/avatar.png (optional).
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

NAME = "📉 Ошибки в отделе продаж | Вебинар 10.12"
MONTHS = [
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
]

token = os.environ["WEBINAR_BOT_TOKEN"]

start_label = "10 декабря"
time_label = "19:00"
start_raw = os.environ.get("WEBINAR_START_AT", "")
if start_raw:
    try:
        msk = datetime.fromisoformat(start_raw).astimezone(ZoneInfo("Europe/Moscow"))
        start_label = f"{msk.day} {MONTHS[msk.month - 1]}"
        time_label = msk.strftime("%H:%M")
    except ValueError:
        pass

SHORT_DESCRIPTION = (
    f"Вебинар «Ошибки при построении отдела продаж» {start_label}, {time_label} МСК. "
    "Твой доступ к эфиру и чек-листу! 🎁"
)
DESCRIPTION = (
    "Привет! 🤖 Этот бот поможет тебе попасть на онлайн-вебинар "
    "«Ошибки при построении отдела продаж» и забрать полезные бонусы.\n\n"
    f"📅 Когда: {start_label} в {time_label} по МСК.\n\n"
    "🎁 Сразу после запуска ты получишь: 📈 Чек-лист «5 признаков неэффективного РОПа» "
    "🔗 Ссылку на трансляцию вебинара. ⏰ Напоминания, чтобы точно не пропустить эфир.\n\n"
    "Жми “Начать”, чтобы забрать подарок и забронировать место! 👇"
)


def call(method, **params):
    url = f"https://api.telegram.org/bot{token}/{method}"
    body = urllib.parse.urlencode(params).encode()
    request = urllib.request.Request(url, data=body, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            result = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"Telegram API error {exc.code} in {method}: {exc.read().decode()[:300]}")
    if not result.get("ok"):
        raise SystemExit(f"Telegram rejected {method}: {result}")
    print(f"{method}: ok")


def main():
    call("setMyName", name=NAME)
    call("setMyShortDescription", short_description=SHORT_DESCRIPTION)
    call("setMyDescription", description=DESCRIPTION)
    print("Profile updated. Optional: set the avatar in BotFather with /setuserpic.")


if __name__ == "__main__":
    main()
