# Telegram Bot

Bot Telegram asincron cu configurare din variabile de mediu, conversație și persistență MySQL.

## Cerințe

- Python 3.10 sau mai nou
- Un token Telegram Bot API
- MySQL 5.7 sau mai nou

## Instalare în PowerShell

```powershell
py -m venv venv
.\venv\Scripts\python.exe -m pip install -e .
Copy-Item .env.example .env
```

Editează `.env` și completează tokenul emis de BotFather, precum și datele de conectare MySQL.
În MySQL, creează baza de date și un utilizator dedicat înainte de pornire:

```sql
CREATE DATABASE telegram_bot CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'telegram_bot'@'localhost' IDENTIFIED BY 'choose_a_strong_password';
GRANT ALL PRIVILEGES ON telegram_bot.* TO 'telegram_bot'@'localhost';
```

Tabelele pentru utilizatori și mesaje sunt create automat la pornirea botului. Numele introdus în conversație este păstrat împreună cu identificatorul și profilul Telegram. Mesajele primite, inclusiv comenzile, textul/caption-ul și metadatele Telegram sunt salvate; fișierele media nu sunt descărcate în baza de date.

## Pornire

```powershell
.\venv\Scripts\python.exe -m telegram_bot
```

Punctul de intrare `main.py` rămâne disponibil:

```powershell
.\venv\Scripts\python.exe .\main.py
```

## Teste

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Structură

```text
telegram_bot/
    __main__.py
    bot.py
    conversation.py
    settings.py
    storage.py
tests/
    test_conversation.py
    test_settings.py
```

Tokenul și parola bazei de date nu trebuie salvate în cod sau publicate. Dacă tokenul vechi a fost expus, revocă-l prin BotFather și folosește unul nou în `.env`.