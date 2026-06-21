"""
Работа с базой данных SQLite3
Таблица: tasks (id, text, user, created_at)
"""

import aiosqlite
from datetime import datetime
from typing import List, Tuple, Optional
from config import DATABASE_PATH


class Database:
    def __init__(self):
        self._conn = None

    async def _ensure_connection(self):
        """Проверить и восстановить соединение, если необходимо"""
        if self._conn is None:
            await self.init()

    async def init(self):
        """Инициализация базы данных и создание таблицы"""
        self._conn = await aiosqlite.connect(DATABASE_PATH)
        await self._conn.execute("PRAGMA foreign_keys = ON")

        # Таблица задач
        await self._conn.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                user INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        await self._conn.commit()

    async def add_task(self, user_id: int, text: str) -> int:
        """
        Добавить новую задачу
        Возвращает ID созданной задачи
        """
        await self._ensure_connection()
        cursor = await self._conn.execute(
            "INSERT INTO tasks (user, text) VALUES (?, ?)",
            (user_id, text)
        )
        await self._conn.commit()
        return cursor.lastrowid

    async def get_tasks(self, user_id: int) -> List[Tuple]:
        """
        Получить все задачи пользователя в порядке добавления (сначала старые)
        """
        await self._ensure_connection()
        cursor = await self._conn.execute(
            "SELECT id, text, created_at FROM tasks WHERE user = ? ORDER BY created_at ASC",
            (user_id,)
        )
        return await cursor.fetchall()

    async def delete_task(self, task_id: int, user_id: int) -> bool:
        """
        Удалить задачу по ID (только если она принадлежит пользователю)
        """
        await self._ensure_connection()
        cursor = await self._conn.execute(
            "DELETE FROM tasks WHERE id = ? AND user = ?",
            (task_id, user_id)
        )
        await self._conn.commit()
        return cursor.rowcount > 0

    async def get_task_count(self, user_id: int) -> int:
        """Получить количество задач пользователя"""
        await self._ensure_connection()
        cursor = await self._conn.execute(
            "SELECT COUNT(*) FROM tasks WHERE user = ?",
            (user_id,)
        )
        result = await cursor.fetchone()
        return result[0] if result else 0

    async def close(self):
        """Закрыть соединение с БД"""
        if self._conn:
            await self._conn.close()