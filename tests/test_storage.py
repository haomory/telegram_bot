import json
import unittest
from datetime import datetime, timezone
from typing import cast

from aiomysql import Pool
from telegram import Chat, Message, Update, User

from telegram_bot.settings import Settings
from telegram_bot.storage import MySQLStorage


class FakeCursor:
    def __init__(self) -> None:
        self.executions: list[tuple[str, tuple[object, ...] | None]] = []

    async def __aenter__(self) -> FakeCursor:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def execute(
        self, query: str, values: tuple[object, ...] | None = None
    ) -> None:
        self.executions.append((query, values))


class FakeConnection:
    def __init__(self) -> None:
        from unittest.mock import AsyncMock

        self.fake_cursor = FakeCursor()
        self.commit = AsyncMock()
        self.rollback = AsyncMock()

    def cursor(self) -> FakeCursor:
        return self.fake_cursor


class FakePool:
    def __init__(self, connection: FakeConnection) -> None:
        self.connection = connection

    def acquire(self) -> FakePool:
        return self

    async def __aenter__(self) -> FakeConnection:
        return self.connection

    async def __aexit__(self, *args: object) -> None:
        return None


class MySQLStorageTests(unittest.IsolatedAsyncioTestCase):
    async def test_records_user_and_incoming_message_in_one_transaction(self) -> None:
        settings = Settings(
            bot_token="test-token",
            mysql_host="localhost",
            mysql_port=3306,
            mysql_user="bot-user",
            mysql_password="test-password",
            mysql_database="telegram_bot",
        )
        storage = MySQLStorage(settings)
        connection = FakeConnection()
        storage._pool = cast(Pool, FakePool(connection))
        user = User(id=42, first_name="Mara", is_bot=False)
        message = Message(
            message_id=15,
            date=datetime.now(timezone.utc),
            chat=Chat(id=42, type="private"),
            from_user=user,
            text="Salut",
        )
        update = Update(update_id=123, message=message)

        await storage.record_incoming_message(update)

        self.assertEqual(len(connection.fake_cursor.executions), 2)
        _, message_values = connection.fake_cursor.executions[1]
        self.assertIsNotNone(message_values)
        assert message_values is not None
        self.assertEqual(message_values[:6], (123, 15, 42, 42, "text", "Salut"))
        self.assertEqual(json.loads(message_values[6])["text"], "Salut")
        connection.commit.assert_awaited_once()
        connection.rollback.assert_not_awaited()