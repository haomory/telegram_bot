import logging

from telegram import Update
from telegram.ext import (
    Application,
    ApplicationHandlerStop,
    ContextTypes,
    MessageHandler,
    filters,
)

from telegram_bot.conversation import ConversationController
from telegram_bot.settings import Settings
from telegram_bot.storage import MySQLStorage

logger = logging.getLogger(__name__)


class TelegramBot:
    def __init__(self, settings: Settings) -> None:
        self._storage = MySQLStorage(settings)
        self._application = (
            Application.builder()
            .token(settings.bot_token)
            .post_init(self._initialize_storage)
            .post_shutdown(self._close_storage)
            .build()
        )
        self._conversation = ConversationController(self._storage)
        self._application.add_handler(
            MessageHandler(filters.ALL, self._record_message),
            group=-1,
        )
        self._application.add_handler(self._conversation.build_handler())

    def run(self) -> None:
        self._application.run_polling(allowed_updates=Update.ALL_TYPES)

    async def _initialize_storage(self, application: Application) -> None:
        await self._storage.connect()

    async def _close_storage(self, application: Application) -> None:
        await self._storage.close()

    async def _record_message(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> None:
        try:
            await self._storage.record_incoming_message(update)
        except Exception as error:
            logger.exception("Nu am putut salva mesajul primit în MySQL.")
            message = update.effective_message
            if message is not None:
                try:
                    await message.reply_text(
                        "Nu am putut salva mesajul. Te rog încearcă din nou puțin mai târziu."
                    )
                except Exception:
                    logger.exception("Nu am putut trimite notificarea de eroare.")
            raise ApplicationHandlerStop from error