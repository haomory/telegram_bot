from telegram import ReplyKeyboardRemove, Update
from telegram.ext import (
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from telegram_bot.storage import MySQLStorage


class ConversationController:
    NAME, OBJECTIVE = range(2)

    def __init__(self, storage: MySQLStorage) -> None:
        self._storage = storage

    def build_handler(self) -> ConversationHandler:
        return ConversationHandler(
            entry_points=[CommandHandler("start", self.start)],
            states={
                self.NAME: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.receive_name)
                ],
                self.OBJECTIVE: [
                    MessageHandler(
                        filters.TEXT & ~filters.COMMAND,
                        self.receive_objective,
                    )
                ],
            },
            fallbacks=[CommandHandler("cancel", self.cancel)],
        )

    async def start(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> int:
        message = update.effective_message
        if message is None:
            return ConversationHandler.END

        await message.reply_text(
            "Salut! Sunt pregătit. Cum te numești?\n"
            "Mesajele și metadatele mesajelor trimise sunt salvate în baza de date.\n"
            "(Trimite /cancel oricând pentru a opri discuția)"
        )
        return self.NAME

    async def receive_name(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> int:
        message = update.effective_message
        if message is None or message.text is None:
            return ConversationHandler.END

        name = message.text.strip()
        user = update.effective_user
        if not name or user is None:
            return ConversationHandler.END

        await self._storage.save_display_name(user, name)
        context.user_data["name"] = name
        await message.reply_text(
            f"Încântat, {name}! Care este scopul principal al acestui bot?"
        )
        return self.OBJECTIVE

    async def receive_objective(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> int:
        message = update.effective_message
        if message is None or message.text is None:
            return ConversationHandler.END

        name = context.user_data.get("name", "Utilizator")
        objective = message.text.strip()
        await message.reply_text(
            f"Am înregistrat datele:\n"
            f"• Nume: {name}\n"
            f"• Scop: {objective}\n\n"
            f"Apasă /start dacă vrei să o luăm de la capăt.",
            reply_markup=ReplyKeyboardRemove(),
        )
        return ConversationHandler.END

    async def cancel(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> int:
        message = update.effective_message
        if message is not None:
            await message.reply_text(
                "Conversație anulată. Trimite /start pentru a reîncepe.",
                reply_markup=ReplyKeyboardRemove(),
            )
        context.user_data.pop("name", None)
        return ConversationHandler.END