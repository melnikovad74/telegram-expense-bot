import asyncio
import logging
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("WEBINAR_BOT_TOKEN")
DB_PATH = os.getenv("WEBINAR_DB_PATH", "webinar.db")
START_AT_RAW = os.getenv("WEBINAR_START_AT", "")
WEBINAR_LINK = os.getenv("WEBINAR_LINK", "")
CHECKLIST_LINK = os.getenv("CHECKLIST_LINK", "")

MSK = ZoneInfo("Europe/Moscow")
REMINDER_CHECK_SECONDS = 30

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_config():
    if not TOKEN:
        raise SystemExit("Не найден WEBINAR_BOT_TOKEN. Добавьте переменную окружения WEBINAR_BOT_TOKEN.")
    if not WEBINAR_LINK:
        raise SystemExit("Не найден WEBINAR_LINK. Добавьте ссылку на трансляцию вебинара.")
    if not CHECKLIST_LINK:
        raise SystemExit("Не найден CHECKLIST_LINK. Добавьте ссылку на чек-лист (PDF или Google Docs).")
    try:
        start = datetime.fromisoformat(START_AT_RAW)
    except ValueError:
        raise SystemExit(
            "WEBINAR_START_AT должен быть в формате ISO 8601 с часовым поясом, "
            "например 2026-12-10T19:00:00+03:00."
        )
    if start.tzinfo is None:
        raise SystemExit("WEBINAR_START_AT должен содержать часовой пояс, например +03:00 для МСК.")
    return start.astimezone(timezone.utc)


START_AT = load_config()
MSK_START = START_AT.astimezone(MSK)
TIME_LABEL = MSK_START.strftime("%H:%M")
DATE_LABEL = MSK_START.strftime("%d.%m")

STAGES = [
    ("24h", START_AT - timedelta(hours=24),
     f"⏳ Завтра в {TIME_LABEL} по МСК! Успели скачать подарок? Если нет — вот чек-лист: {CHECKLIST_LINK}"),
    ("3h", START_AT - timedelta(hours=3),
     f"🚀 Вебинар через 3 часа! Готовьте вопросы по KPI и конверсиям. Ссылка: {WEBINAR_LINK}"),
    ("1h", START_AT - timedelta(hours=1),
     f"🔔 Старт через 60 минут! Заварите кофе, подключайтесь по ссылке: {WEBINAR_LINK}"),
    ("5m", START_AT - timedelta(minutes=5),
     f"❗ Поехали! Переходите по ссылке: {WEBINAR_LINK}"),
]

WELCOME_TEXT = (
    "🔥 Добро пожаловать на вебинар «Ошибки при построении отдела продаж»!\n\n"
    f"📅 Когда: {DATE_LABEL} в {TIME_LABEL} по МСК.\n\n"
    "Чтобы получить ссылку на эфир, подтвердите участие:\n"
    "✅ Я готов системно растить бизнес\n"
    "✅ Вкладываю время и деньги в развитие\n\n"
    "Вебинар для вас, если:\n"
    "• Вы предприниматель/топ-менеджер\n"
    "• Устали от слива бюджета в отделе продаж\n"
    "• Хотите получать предсказуемую прибыль\n\n"
    "👇 Жмите кнопку ниже, чтобы получить ссылку и полезный материал — сразу!"
)

GIFT_TEXT = (
    "🎁 Ваш подарок: «Чек-лист: 5 признаков неэффективного РОПа»\n\n"
    "Скачай и проверь своего руководителя:\n"
    "• Какие задачи НЕ должен решать РОП\n"
    "• Как оценить его реальную нагрузку\n"
    "• Сигналы, что он тормозит рост\n\n"
    f"📥 Скачать: {CHECKLIST_LINK}\n\n"
    f"🔗 Ссылка на вебинар: {WEBINAR_LINK}\n"
    "Сохраните ссылку! За 1 час до старта я напомню вам о начале."
)


def gift_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🎁 Получить!", callback_data="webinar_get"),
    ]])


def db():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS webinar_users (
            user_id INTEGER PRIMARY KEY,
            chat_id INTEGER NOT NULL,
            created_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS webinar_reminders (
            user_id INTEGER NOT NULL,
            stage TEXT NOT NULL,
            sent_at TEXT NOT NULL,
            PRIMARY KEY (user_id, stage)
        )""")


def register_user(user_id: int, chat_id: int):
    with db() as con:
        con.execute(
            """INSERT INTO webinar_users(user_id, chat_id, created_at) VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET chat_id=EXCLUDED.chat_id""",
            (user_id, chat_id, datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )


def due_stages(user_id: int, now: datetime):
    with db() as con:
        sent = {row["stage"] for row in con.execute(
            "SELECT stage FROM webinar_reminders WHERE user_id=?", (user_id,)
        )}
    return [stage for stage in STAGES if stage[1] <= now and stage[0] not in sent]


def mark_reminders_sent(user_id: int, stages, now: datetime):
    with db() as con:
        for stage in stages:
            con.execute(
                "INSERT OR IGNORE INTO webinar_reminders(user_id, stage, sent_at) VALUES (?, ?, ?)",
                (user_id, stage[0], now.isoformat(timespec="seconds")),
            )


async def send_due_reminders(bot: Bot, now: datetime = None):
    now = now or datetime.now(timezone.utc)
    if now >= START_AT:
        return 0
    with db() as con:
        users = con.execute("SELECT user_id, chat_id FROM webinar_users").fetchall()
    sent_count = 0
    for user in users:
        due = due_stages(user["user_id"], now)
        if not due:
            continue
        latest = due[-1]
        try:
            await bot.send_message(user["chat_id"], latest[2])
        except Exception:
            logger.exception("Не удалось отправить напоминание пользователю %s", user["user_id"])
            continue
        mark_reminders_sent(user["user_id"], due, now)
        sent_count += 1
    return sent_count


async def reminder_loop(bot: Bot):
    while True:
        try:
            await send_due_reminders(bot)
        except Exception:
            logger.exception("Ошибка в задаче напоминаний")
        await asyncio.sleep(REMINDER_CHECK_SECONDS)


async def main():
    init_db()
    bot = Bot(TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    @dp.message(CommandStart())
    async def start(message: Message):
        await message.answer(WELCOME_TEXT, reply_markup=gift_keyboard())

    @dp.callback_query(F.data == "webinar_get")
    async def get_gift(call: CallbackQuery):
        register_user(call.from_user.id, call.message.chat.id)
        await call.message.answer(GIFT_TEXT)
        await call.answer("Готово! Проверьте сообщения.")

    reminder_task = asyncio.create_task(reminder_loop(bot))
    try:
        await dp.start_polling(bot)
    finally:
        reminder_task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
