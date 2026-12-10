import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from telegram.ext import ConversationHandler

from telegram_bot.conversation import ConversationController


class ConversationControllerTests(unittest.IsolatedAsyncioTestCase):
    async def test_start_asks_for_name(self) -> None:
        controller = ConversationController(AsyncMock())
        message = SimpleNamespace(reply_text=AsyncMock())
        update = SimpleNamespace(effective_message=message)

        state = await controller.start(update, SimpleNamespace(user_data={}))

        self.assertEqual(state, controller.NAME)
        message.reply_text.assert_awaited_once()

    async def test_receive_name_saves_name_and_advances(self) -> None:
        storage = AsyncMock()
        controller = ConversationController(storage)
        message = SimpleNamespace(text="Mara", reply_text=AsyncMock())
        context = SimpleNamespace(user_data={})
        user = SimpleNamespace(id=42)
        update = SimpleNamespace(effective_message=message, effective_user=user)

        state = await controller.receive_name(update, context)

        self.assertEqual(state, controller.OBJECTIVE)
        self.assertEqual(context.user_data["name"], "Mara")
        storage.save_display_name.assert_awaited_once_with(user, "Mara")
        message.reply_text.assert_awaited_once()

    async def test_receive_objective_finishes_conversation(self) -> None:
        controller = ConversationController(AsyncMock())
        message = SimpleNamespace(text="Organizare", reply_text=AsyncMock())
        context = SimpleNamespace(user_data={"name": "Mara"})
        update = SimpleNamespace(effective_message=message)

        state = await controller.receive_objective(update, context)

        self.assertEqual(state, ConversationHandler.END)
        self.assertIn("Mara", message.reply_text.await_args.args[0])
        self.assertIn("Organizare", message.reply_text.await_args.args[0])