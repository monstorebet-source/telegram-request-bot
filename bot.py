"""
Telegram Request Bot
Collects client requests through a step-by-step form and sends them to the admin,
who can accept or decline each one with a button. The client is notified either way.
"""

import asyncio
import io
import logging
import os
from html import escape
from pathlib import Path

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup,
                           KeyboardButton, Message, ReplyKeyboardMarkup, ReplyKeyboardRemove)
from dotenv import load_dotenv

# ---------- settings ----------
# .env is read from the bot's own folder, in any Notepad encoding.
ENV_PATH = Path(__file__).resolve().with_name(".env")
if ENV_PATH.exists():
    raw = ENV_PATH.read_bytes()
    enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    load_dotenv(stream=io.StringIO(raw.decode(enc)), override=True)

TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0").strip() or 0)

# Edit these to fit the business
BUSINESS_NAME = os.getenv("BUSINESS_NAME", "Studio")
SERVICES = ["Website", "Telegram bot", "Discord bot", "Roblox script", "Other"]
SERVICES_TEXT = (
    "<b>Our services</b>\n\n"
    "• Websites and landing pages\n"
    "• Telegram and Discord bots\n"
    "• Roblox scripts and UI\n"
    "• Animations and short videos\n\n"
    "Press «📝 Leave a request» and we'll get back to you."
)
CONTACTS_TEXT = os.getenv("CONTACTS_TEXT", "Write to us right here, or leave a request and we'll reply.")

BTN_REQUEST = "📝 Leave a request"
BTN_SERVICES = "💼 Services"
BTN_CONTACTS = "📞 Contacts"
BTN_CANCEL = "❌ Cancel"

# ---------- keyboards ----------
main_menu = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text=BTN_REQUEST)],
              [KeyboardButton(text=BTN_SERVICES), KeyboardButton(text=BTN_CONTACTS)]],
    resize_keyboard=True,
)
cancel_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=BTN_CANCEL)]], resize_keyboard=True)
contact_kb = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="📱 Share my phone number", request_contact=True)],
              [KeyboardButton(text=BTN_CANCEL)]],
    resize_keyboard=True,
)


def services_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=s, callback_data=f"svc:{i}")] for i, s in enumerate(SERVICES)
    ])


confirm_kb = InlineKeyboardMarkup(inline_keyboard=[[
    InlineKeyboardButton(text="✅ Send", callback_data="form:send"),
    InlineKeyboardButton(text="✏️ Start over", callback_data="form:restart"),
]])


def admin_kb(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Accept", callback_data=f"adm:ok:{user_id}"),
        InlineKeyboardButton(text="❌ Decline", callback_data=f"adm:no:{user_id}"),
    ]])


# ---------- form ----------
class Form(StatesGroup):
    name = State()
    service = State()
    details = State()
    contact = State()
    confirm = State()


router = Router()


def summary(data: dict) -> str:
    return (
        f"<b>Name:</b> {escape(data['name'])}\n"
        f"<b>Service:</b> {escape(data['service'])}\n"
        f"<b>Details:</b> {escape(data['details'])}\n"
        f"<b>Contact:</b> {escape(data['contact'])}"
    )


@router.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        f"Hi, {escape(message.from_user.first_name)}! 👋\n"
        f"This is the <b>{escape(BUSINESS_NAME)}</b> bot. Choose what you need below.",
        reply_markup=main_menu,
    )


@router.message(Command("cancel"))
@router.message(F.text == BTN_CANCEL)
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Cancelled. Back to the menu.", reply_markup=main_menu)


@router.message(StateFilter(None), F.text == BTN_SERVICES)
async def services(message: Message):
    await message.answer(SERVICES_TEXT)


@router.message(StateFilter(None), F.text == BTN_CONTACTS)
async def contacts(message: Message):
    await message.answer(escape(CONTACTS_TEXT))


@router.message(StateFilter(None), F.text == BTN_REQUEST)
async def form_start(message: Message, state: FSMContext):
    await state.set_state(Form.name)
    await message.answer("Step 1/4. What's your name?", reply_markup=cancel_kb)


@router.message(Form.name, F.text)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text[:100])
    await state.set_state(Form.service)
    await message.answer("Step 2/4. Which service do you need?", reply_markup=services_kb())


@router.callback_query(Form.service, F.data.startswith("svc:"))
async def form_service(callback: CallbackQuery, state: FSMContext):
    service = SERVICES[int(callback.data.split(":")[1])]
    await state.update_data(service=service)
    await state.set_state(Form.details)
    await callback.message.edit_text(f"Step 2/4. Service: <b>{escape(service)}</b> ✅")
    await callback.message.answer("Step 3/4. Describe the task: what you need, deadline, budget.",
                                  reply_markup=cancel_kb)
    await callback.answer()


@router.message(Form.service)
async def form_service_text(message: Message):
    await message.answer("Please pick a service with the buttons above 👆")


@router.message(Form.details, F.text)
async def form_details(message: Message, state: FSMContext):
    await state.update_data(details=message.text[:1500])
    await state.set_state(Form.contact)
    await message.answer("Step 4/4. How can we contact you? Share your phone or type your @username.",
                         reply_markup=contact_kb)


@router.message(Form.contact, F.contact)
@router.message(Form.contact, F.text)
async def form_contact(message: Message, state: FSMContext):
    contact = message.contact.phone_number if message.contact else message.text[:100]
    if message.from_user.username:
        contact += f" (@{message.from_user.username})"
    await state.update_data(contact=contact)
    await state.set_state(Form.confirm)
    data = await state.get_data()
    await message.answer("Almost done!", reply_markup=ReplyKeyboardRemove())
    await message.answer(f"Check your request:\n\n{summary(data)}", reply_markup=confirm_kb)


@router.callback_query(Form.confirm, F.data == "form:restart")
async def form_restart(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(Form.name)
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer("Let's start over. Step 1/4. What's your name?", reply_markup=cancel_kb)
    await callback.answer()


@router.callback_query(Form.confirm, F.data == "form:send")
async def form_send(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    await state.clear()
    user = callback.from_user
    await bot.send_message(
        ADMIN_ID,
        f"🆕 <b>New request</b> from <a href=\"tg://user?id={user.id}\">{escape(user.full_name)}</a>\n\n"
        f"{summary(data)}",
        reply_markup=admin_kb(user.id),
    )
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer("✅ Request sent! We'll reply soon.", reply_markup=main_menu)
    await callback.answer()


@router.callback_query(F.data.startswith("adm:"))
async def admin_decision(callback: CallbackQuery, bot: Bot):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Only the admin can do this.", show_alert=True)
        return
    _, decision, user_id = callback.data.split(":")
    accepted = decision == "ok"
    text = ("✅ Your request was accepted! We'll contact you shortly." if accepted
            else "Sorry, we can't take your request right now.")
    try:
        await bot.send_message(int(user_id), text)
    except Exception:
        logging.warning("Could not notify user %s", user_id)
    status = "✅ <b>Accepted</b>" if accepted else "❌ <b>Declined</b>"
    await callback.message.edit_text(f"{callback.message.html_text}\n\n{status}", reply_markup=None)
    await callback.answer("Done")


async def main():
    if not TOKEN:
        raise SystemExit(f"BOT_TOKEN is empty. Put it in {ENV_PATH}")
    if not ADMIN_ID:
        raise SystemExit(f"ADMIN_ID is empty. Put your Telegram id in {ENV_PATH}")
    logging.basicConfig(level=logging.INFO)
    bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    print("Bot is running. Press Ctrl+C to stop.")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
