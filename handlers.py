"""
Обработчики команд и кнопок
Поддерживает: команды /start, /add, /list, /list_csv и кнопки
"""

import csv
import io
from datetime import datetime  # <-- ДОБАВЛЯЕМ ИМПОРТ
from aiogram import Router, types, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

from database import Database

router = Router()
db = Database()


# ============ КЛАВИАТУРЫ ============
def get_main_keyboard():
    """
    Главная клавиатура с кнопками для управления задачами
    Пользователь может нажимать кнопки вместо ввода команд
    """
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Добавить задачу")],
            [KeyboardButton(text="📋 Список задач")],
            [KeyboardButton(text="📊 Выгрузить CSV")]
        ],
        resize_keyboard=True
    )


# ============ FSM СОСТОЯНИЯ ДЛЯ ДОБАВЛЕНИЯ ============
class AddTaskStates(StatesGroup):
    """Состояния для процесса добавления задачи"""
    waiting_for_text = State()


# ============ /start — ПРИВЕТСТВИЕ ============
@router.message(Command("start"))
async def start_handler(message: types.Message):
    """
    Обработчик команды /start
    Приветствует пользователя и показывает клавиатуру
    """
    await message.answer(
        "👋 Привет! Я бот для управления задачами.\n\n"
        "Ты можешь:\n"
        "• Нажимать кнопки ниже\n"
        "• Или вводить команды: /add, /list, /list_csv\n\n"
        "Попробуй добавить свою первую задачу!",
        reply_markup=get_main_keyboard()
    )


# ============ КНОПКА / КОМАНДА /add ============
@router.message(Command("add"))
@router.message(F.text == "➕ Добавить задачу")
async def add_task_start(message: types.Message, state: FSMContext):
    """
    Обработчик команды /add или кнопки "➕ Добавить задачу"
    Запускает процесс добавления новой задачи
    """
    await state.set_state(AddTaskStates.waiting_for_text)
    await message.answer(
        "✏️ Введи текст задачи:",
        reply_markup=types.ReplyKeyboardRemove()
    )


@router.message(StateFilter(AddTaskStates.waiting_for_text))
async def add_task_save(message: types.Message, state: FSMContext):
    """
    Сохраняет введённый текст задачи в базу данных
    """
    text = message.text.strip()

    if not text:
        await message.answer("❌ Задача не может быть пустой! Попробуй снова:")
        return

    if len(text) > 500:
        await message.answer("❌ Задача слишком длинная (макс 500 символов)!")
        return

    user_id = message.from_user.id

    task_id = await db.add_task(user_id, text)
    await state.clear()

    count = await db.get_task_count(user_id)

    await message.answer(
        f"✅ Задача добавлена! (ID: {task_id})\n"
        f"📊 Всего задач: {count}",
        reply_markup=get_main_keyboard()
    )


# ============ КНОПКА / КОМАНДА /list ============
@router.message(Command("list"))
@router.message(F.text == "📋 Список задач")
async def list_tasks(message: types.Message):
    """
    Обработчик команды /list или кнопки "📋 Список задач"
    Показывает все задачи пользователя в порядке добавления
    """
    user_id = message.from_user.id
    tasks = await db.get_tasks(user_id)

    if not tasks:
        await message.answer(
            "📭 У тебя пока нет задач.\n"
            "Добавь первую через кнопку ➕ Добавить задачу или команду /add"
        )
        return

    text = "📋 <b>Твои задачи:</b>\n\n"
    for task_id, text_task, created_at in tasks:
        date = created_at[:16] if created_at else "неизвестно"
        text += f"<b>{task_id}.</b> {text_task}\n"
        text += f"   🕐 {date}\n\n"

    text += f"📊 <b>Всего задач:</b> {len(tasks)}"

    await message.answer(text, parse_mode="HTML")


# ============ КНОПКА / КОМАНДА /list_csv ============
@router.message(Command("list_csv"))
@router.message(F.text == "📊 Выгрузить CSV")
async def export_csv(message: types.Message):
    """
    Обработчик команды /list_csv или кнопки "📊 Выгрузить CSV"
    Создаёт CSV-файл с задачами и отправляет его пользователю
    """
    user_id = message.from_user.id
    tasks = await db.get_tasks(user_id)

    if not tasks:
        await message.answer(
            "📭 У тебя пока нет задач для выгрузки.\n"
            "Сначала добавь задачи через кнопку ➕ Добавить задачу"
        )
        return

    # Создаём CSV в памяти
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";", quoting=csv.QUOTE_MINIMAL)

    # Заголовки с колонками
    writer.writerow(["ID", "Задача", "Дата создания", "Статус", "Категория"])

    for task_id, text, created_at in tasks:
        writer.writerow([
            task_id,
            text,
            created_at if created_at else "неизвестно",
            "⏳ Ожидает",
            "Общая"
        ])

    csv_bytes = output.getvalue().encode("utf-8-sig")

    # Формируем имя файла с текущей датой
    now = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"tasks_{message.from_user.id}_{now}.csv"

    await message.answer_document(
        types.BufferedInputFile(
            csv_bytes,
            filename=filename
        ),
        caption=f"📊 Выгружено задач: {len(tasks)}\n"
                f"Формат: CSV (UTF-8 с BOM для Excel)"
    )


# ============ КНОПКА ОТМЕНЫ ============
@router.message(Command("cancel"))
async def cancel_handler(message: types.Message, state: FSMContext):
    """
    Отмена текущего действия
    """
    current_state = await state.get_state()
    if current_state is None:
        await message.answer("❌ Нет активных действий для отмены.")
        return

    await state.clear()
    await message.answer(
        "❌ Действие отменено.",
        reply_markup=get_main_keyboard()
    )