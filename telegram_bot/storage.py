import json

import aiomysql
from aiomysql import Pool
from aiomysql.cursors import Cursor
from telegram import Update, User

from telegram_bot.settings import Settings


class MySQLStorage:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._pool: Pool | None = None

    async def connect(self) -> None:
        if self._pool is not None:
            return

        self._pool = await aiomysql.create_pool(
            host=self._settings.mysql_host,
            port=self._settings.mysql_port,
            user=self._settings.mysql_user,
            password=self._settings.mysql_password,
            db=self._settings.mysql_database,
            minsize=1,
            maxsize=10,
            pool_recycle=3600,
            charset="utf8mb4",
            autocommit=False,
        )
        try:
            await self._create_tables()
        except Exception:
            await self.close()
            raise

    async def close(self) -> None:
        if self._pool is None:
            return

        self._pool.close()
        await self._pool.wait_closed()
        self._pool = None

    async def record_incoming_message(self, update: Update) -> None:
        user = update.effective_user
        message = update.effective_message
        chat = update.effective_chat
        if user is None or message is None or chat is None:
            return

        message_text = message.text or message.caption
        payload = json.dumps(message.to_dict(), ensure_ascii=False, default=str)
        content_type = self._get_content_type(message)
        pool = self._require_pool()

        async with pool.acquire() as connection:
            try:
                async with connection.cursor() as cursor:
                    await self._upsert_user(cursor, user, None)
                    await cursor.execute(
                        """
                        INSERT INTO telegram_messages (
                            telegram_update_id,
                            telegram_message_id,
                            telegram_user_id,
                            chat_id,
                            content_type,
                            message_text,
                            payload
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON DUPLICATE KEY UPDATE id = id
                        """,
                        (
                            update.update_id,
                            message.message_id,
                            user.id,
                            chat.id,
                            content_type,
                            message_text,
                            payload,
                        ),
                    )
                await connection.commit()
            except Exception:
                await connection.rollback()
                raise

    async def save_display_name(self, user: User, display_name: str) -> None:
        pool = self._require_pool()
        async with pool.acquire() as connection:
            try:
                async with connection.cursor() as cursor:
                    await self._upsert_user(cursor, user, display_name)
                await connection.commit()
            except Exception:
                await connection.rollback()
                raise

    async def _create_tables(self) -> None:
        pool = self._require_pool()
        async with pool.acquire() as connection:
            async with connection.cursor() as cursor:
                await cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS telegram_users (
                        telegram_user_id BIGINT NOT NULL PRIMARY KEY,
                        display_name VARCHAR(255) NULL,
                        telegram_username VARCHAR(255) NULL,
                        first_name VARCHAR(255) NOT NULL,
                        last_name VARCHAR(255) NULL,
                        created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
                        updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
                            ON UPDATE CURRENT_TIMESTAMP(6)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    """
                )
                await cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS telegram_messages (
                        id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                        telegram_update_id BIGINT UNSIGNED NOT NULL UNIQUE,
                        telegram_message_id BIGINT UNSIGNED NOT NULL,
                        telegram_user_id BIGINT NOT NULL,
                        chat_id BIGINT NOT NULL,
                        content_type VARCHAR(32) NOT NULL,
                        message_text LONGTEXT NULL,
                        payload LONGTEXT NOT NULL,
                        created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
                        INDEX idx_user_created_at (telegram_user_id, created_at),
                        CONSTRAINT fk_telegram_messages_user
                            FOREIGN KEY (telegram_user_id)
                            REFERENCES telegram_users (telegram_user_id)
                            ON DELETE CASCADE
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    """
                )

    async def _upsert_user(
        self, cursor: Cursor, user: User, display_name: str | None
    ) -> None:
        await cursor.execute(
            """
            INSERT INTO telegram_users (
                telegram_user_id,
                display_name,
                telegram_username,
                first_name,
                last_name
            ) VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                display_name = COALESCE(VALUES(display_name), display_name),
                telegram_username = VALUES(telegram_username),
                first_name = VALUES(first_name),
                last_name = VALUES(last_name)
            """,
            (
                user.id,
                display_name,
                user.username,
                user.first_name,
                user.last_name,
            ),
        )

    def _require_pool(self) -> Pool:
        if self._pool is None:
            raise RuntimeError("Conexiunea MySQL nu a fost inițializată.")
        return self._pool

    @staticmethod
    def _get_content_type(message: object) -> str:
        if getattr(message, "text", None) is not None:
            return "text"
        if getattr(message, "caption", None) is not None:
            return "captioned_media"

        media_fields = (
            "animation",
            "audio",
            "contact",
            "dice",
            "document",
            "game",
            "location",
            "photo",
            "poll",
            "sticker",
            "venue",
            "video",
            "video_note",
            "voice",
        )
        for field in media_fields:
            if getattr(message, field, None) is not None:
                return field
        return "other"