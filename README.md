# Telegram Request Bot

A Telegram bot that collects client requests and sends them to the business owner. Written in Python (aiogram 3).

## Demo

[![Telegram Request Bot demo](https://img.youtube.com/vi/p0NQFBqe15M/maxresdefault.jpg)](https://youtu.be/p0NQFBqe15M)

▶ Watch on YouTube: https://youtu.be/p0NQFBqe15M

## Features

- Main menu with buttons: **Leave a request**, **Services**, **Contacts**
- Step-by-step request form: name → service (buttons) → task details → contact
- Phone number sharing with one tap
- Preview of the request before sending, with a "start over" option
- Request arrives to the admin with **Accept** / **Decline** buttons
- The client gets notified about the decision automatically
- Cancel at any step with a button or `/cancel`

## Setup

1. Install Python 3.10 or newer.
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and fill in:
   - `BOT_TOKEN` – token from [@BotFather](https://t.me/BotFather)
   - `ADMIN_ID` – Telegram id of the person who receives requests (get it from @userinfobot)
4. Run:
   ```
   python bot.py
   ```
5. The admin must press **Start** in the bot once, so the bot is allowed to message them.

Services, texts and button names are set at the top of `bot.py` and are easy to change for any business.

---

Custom bots on request: request forms, shops, bookings, notifications.
