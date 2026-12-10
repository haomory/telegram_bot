import logging

from telegram_bot.bot import TelegramBot
from telegram_bot.settings import Settings


def main() -> None:
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO,
    )
    try:
        settings = Settings.from_environment()
    except ValueError as error:
        raise SystemExit(str(error)) from error

    TelegramBot(settings).run()


if __name__ == "__main__":
    main()