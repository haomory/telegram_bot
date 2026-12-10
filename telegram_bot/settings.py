from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True, slots=True)
class Settings:
    bot_token: str
    mysql_host: str
    mysql_port: int
    mysql_user: str
    mysql_password: str
    mysql_database: str

    @classmethod
    def from_environment(cls) -> Settings:
        load_dotenv()
        bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        mysql_host = os.getenv("MYSQL_HOST", "").strip()
        mysql_port_value = os.getenv("MYSQL_PORT", "3306").strip()
        mysql_user = os.getenv("MYSQL_USER", "").strip()
        mysql_password = os.getenv("MYSQL_PASSWORD", "").strip()
        mysql_database = os.getenv("MYSQL_DATABASE", "").strip()

        missing = [
            name
            for name, value in (
                ("TELEGRAM_BOT_TOKEN", bot_token),
                ("MYSQL_HOST", mysql_host),
                ("MYSQL_USER", mysql_user),
                ("MYSQL_PASSWORD", mysql_password),
                ("MYSQL_DATABASE", mysql_database),
            )
            if not value
        ]
        if missing:
            raise ValueError(
                f"Variabile de configurare lipsă în .env: {', '.join(missing)}"
            )

        try:
            mysql_port = int(mysql_port_value)
        except ValueError as error:
            raise ValueError("MYSQL_PORT trebuie să fie un număr întreg.") from error

        if not 1 <= mysql_port <= 65535:
            raise ValueError("MYSQL_PORT trebuie să fie între 1 și 65535.")

        return cls(
            bot_token=bot_token,
            mysql_host=mysql_host,
            mysql_port=mysql_port,
            mysql_user=mysql_user,
            mysql_password=mysql_password,
            mysql_database=mysql_database,
        )