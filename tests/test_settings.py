import os
import unittest
from unittest.mock import patch

from telegram_bot.settings import Settings


class SettingsTests(unittest.TestCase):
    @patch("telegram_bot.settings.load_dotenv")
    def test_reads_token_from_environment(self, load_dotenv: object) -> None:
        environment = {
            "TELEGRAM_BOT_TOKEN": "test-token",
            "MYSQL_HOST": "localhost",
            "MYSQL_PORT": "3306",
            "MYSQL_USER": "bot-user",
            "MYSQL_PASSWORD": "test-password",
            "MYSQL_DATABASE": "telegram_bot",
        }
        with patch.dict(os.environ, environment, clear=True):
            settings = Settings.from_environment()

        self.assertEqual(settings.bot_token, "test-token")
        self.assertEqual(settings.mysql_port, 3306)
        load_dotenv.assert_called_once_with()

    @patch("telegram_bot.settings.load_dotenv")
    def test_requires_token(self, load_dotenv: object) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "TELEGRAM_BOT_TOKEN"):
                Settings.from_environment()

        load_dotenv.assert_called_once_with()