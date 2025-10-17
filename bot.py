import asyncio
import json
import os
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command
from dotenv import load_dotenv

# ==============================
# ИНИЦИАЛИЗАЦИЯ
# ==============================
load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise SystemExit("❌ BOT_TOKEN не найден. Создай файл .env с строкой: BOT_TOKEN=12345:ABC...")

bot = Bot(token=TOKEN)
dp = Dispatcher()

DATA_FILE = "data.json"


# ==============================
# РАБОТА С ДАННЫМИ
# ==============================
def ensure_data_file():
    """Создаёт data.json с дефолтной структурой, если его нет или он пуст."""
    if not os.path.exists(DATA_FILE) or os.path.getsize(DATA_FILE) == 0:
        base = {"tasks": [], "finance": {"income": [], "expenses": []}}
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(base, f, ensure_ascii=False, indent=2)

def load_data():
    ensure_data_file()
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ==============================
# КЛАВИАТУРА
# ==============================
def main_menu() -> ReplyKeyboardMarkup:
    kb = [
        [KeyboardButton(text="📅 Задачи"), KeyboardButton(text="💰 Бухгалтерия")],
        [KeyboardButton(text="🗓 Отчёт"), KeyboardButton(text="🗂 Помощь")],
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


# ==============================
# /start
# ==============================
@dp.message(Command("start"))
async def start(message: Message):
    await message.answer(
        f"Здравствуйте, {message.from_user.first_name}! 👋\n"
        "Я ваш ассистент-менеджер. Помогу с задачами и финансами.\n\n"
        "Выберите действие в меню ниже:",
        reply_markup=main_menu(),
    )


# ==============================
# 📅 ЗАДАЧИ
# ==============================
@dp.message(F.text == "📅 Задачи")
async def show_tasks(message: Message):
    data = load_data()
    tasks = data.get("tasks", [])
    if not tasks:
        await message.answer("📭 Задач пока нет. Добавьте командой:\n\n`Добавь задачу: текст`")
        return
    lines = ["📋 *Список задач:*"]
    for i, t in enumerate(tasks, start=1):
        status = "✅" if t.get("done") else "🕓"
        lines.append(f"{i}. {status} {t.get('text', '')}")
    await message.answer("\n".join(lines), parse_mode="Markdown")

@dp.message(lambda m: (m.text or "").lower().startswith("добавь задачу"))
async def add_task(message: Message):
    # формат: "Добавь задачу: текст"
    payload = (message.text or "")
    parts = payload.split(":", 1)
    task_text = parts[1].strip() if len(parts) == 2 else ""
    if not task_text:
        await message.answer("❗ Формат: `Добавь задачу: текст`")
        return
    data = load_data()
    data["tasks"].append({"text": task_text, "done": False, "created": datetime.now().isoformat()})
    save_data(data)
    await message.answer(f"✅ Задача добавлена:\n{task_text}")

@dp.message(lambda m: (m.text or "").lower().startswith("удали задачу"))
async def delete_task(message: Message):
    # формат: "Удали задачу N"
    try:
        num = int((message.text or "").split()[-1])
    except Exception:
        await message.answer("❗ Укажите номер: `Удали задачу 2`")
        return
    data = load_data()
    tasks = data.get("tasks", [])
    if not (1 <= num <= len(tasks)):
        await message.answer("❗ Неверный номер задачи.")
        return
    removed = tasks.pop(num - 1)
    save_data(data)
    await message.answer(f"🗑 Удалена задача: {removed.get('text','')}")

@dp.message(lambda m: (m.text or "").lower().startswith("выполнена задача"))
async def complete_task(message: Message):
    # формат: "Выполнена задача N"
    try:
        num = int((message.text or "").split()[-1])
    except Exception:
        await message.answer("❗ Укажите номер: `Выполнена задача 1`")
        return
    data = load_data()
    tasks = data.get("tasks", [])
    if not (1 <= num <= len(tasks)):
        await message.answer("❗ Неверный номер задачи.")
        return
    tasks[num - 1]["done"] = True
    save_data(data)
    await message.answer(f"🎉 Задача №{num} отмечена как выполненная.")


# ==============================
# 💰 БУХГАЛТЕРИЯ
# ==============================
@dp.message(F.text == "💰 Бухгалтерия")
async def finance_menu(message: Message):
    await message.answer(
        "💼 Раздел бухгалтерии:\n\n"
        "Добавить доход — `Доход: описание, сумма`\n"
        "Добавить расход — `Расход: описание, сумма`\n"
        "Показать баланс — `Баланс`"
    )

@dp.message(lambda m: (m.text or "").lower().startswith("доход"))
async def add_income(message: Message):
    # формат: "Доход: описание, сумма"
    parts = (message.text or "").split(":", 1)
    if len(parts) < 2:
        await message.answer("❗ Формат: `Доход: описание, сумма`")
        return
    try:
        desc, amount = parts[1].split(",", 1)
        desc = desc.strip()
        amount = float(amount.strip().replace(",", "."))
    except Exception:
        await message.answer("❗ Пример: `Доход: Продажа товара, 2500`")
        return

    data = load_data()
    data["finance"]["income"].append({"desc": desc, "amount": amount, "date": datetime.now().isoformat()})
    save_data(data)
    await message.answer(f"💵 Доход добавлен: {desc} (+{amount:.2f})")

@dp.message(lambda m: (m.text or "").lower().startswith("расход"))
async def add_expense(message: Message):
    # формат: "Расход: описание, сумма"
    parts = (message.text or "").split(":", 1)
    if len(parts) < 2:
        await message.answer("❗ Формат: `Расход: описание, сумма`")
        return
    try:
        desc, amount = parts[1].split(",", 1)
        desc = desc.strip()
        amount = float(amount.strip().replace(",", "."))
    except Exception:
        await message.answer("❗ Пример: `Расход: Реклама, 1200`")
        return

    data = load_data()
    data["finance"]["expenses"].append({"desc": desc, "amount": amount, "date": datetime.now().isoformat()})
    save_data(data)
    await message.answer(f"💸 Расход добавлен: {desc} (−{amount:.2f})")

@dp.message(lambda m: (m.text or "").lower() == "баланс")
async def show_balance(message: Message):
    data = load_data()
    income = sum(i.get("amount", 0) for i in data["finance"]["income"])
    expenses = sum(e.get("amount", 0) for e in data["finance"]["expenses"])
    balance = income - expenses

    text = (
        f"📊 *Финансовый отчёт:*\n"
        f"Доходов: +{income:.2f}\n"
        f"Расходов: −{expenses:.2f}\n"
        f"Баланс: *{balance:.2f}*\n\n"
    )
    if balance < 0:
        text += "⚠️ Отрицательный баланс — стоит урезать расходы."
    elif balance < 5000:
        text += "💡 Баланс небольшой — планируйте бюджет внимательнее."
    else:
        text += "✅ Финансы в порядке!"
    await message.answer(text, parse_mode="Markdown")


# ==============================
# 🗓 ОТЧЁТ
# ==============================
@dp.message(F.text == "🗓 Отчёт")
async def report(message: Message):
    data = load_data()
    tasks = data.get("tasks", [])
    done = sum(1 for t in tasks if t.get("done"))
    income = sum(i.get("amount", 0) for i in data["finance"]["income"])
    expenses = sum(e.get("amount", 0) for e in data["finance"]["expenses"])
    balance = income - expenses

    text = (
        f"📆 *Сводный отчёт:*\n"
        f"Задачи: {done}/{len(tasks)} выполнено\n"
        f"Доходов: +{income:.2f}\n"
        f"Расходов: −{expenses:.2f}\n"
        f"Баланс: {balance:.2f}\n\n"
        f"🕓 Обновлено: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
    )
    await message.answer(text, parse_mode="Markdown")


# ==============================
# 🗂 ПОМОЩЬ
# ==============================
@dp.message(F.text == "🗂 Помощь")
async def help_section(message: Message):
    await message.answer(
        "📘 *Команды помощника:*\n\n"
        "🗓 Задачи:\n"
        "• Добавь задачу: текст\n"
        "• Удали задачу N\n"
        "• Выполнена задача N\n"
        "• 📅 Задачи — список задач\n\n"
        "💰 Бухгалтерия:\n"
        "• Доход: описание, сумма\n"
        "• Расход: описание, сумма\n"
        "• Баланс — текущее состояние\n\n"
        "🗓 Отчёт — сводка по делам и финансам",
        parse_mode="Markdown",
    )


# ==============================
# ЗАПУСК
# ==============================
async def main():
    print("✅ Бот запущен и готов к работе")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
