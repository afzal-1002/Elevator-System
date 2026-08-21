from __future__ import annotations

import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from app.api_client import (
    ApiError,
    create_ticket,
    link_technician,
    lookup_elevator,
    mark_ticket_on_site,
    resolve_ticket,
)
from app.config import get_settings
from app.constants import ISSUE_TYPES, REPORT_TYPE_EMERGENCY

logger = logging.getLogger(__name__)

# Conversation states — mirrors the portal's report form step for step:
# where (via the code), what kind of report, what's wrong (NORMAL only),
# a short description, an optional photo, an optional phone number.
AWAITING_CODE, CHOOSING_ACTION, CHOOSING_ISSUE, TYPING_DESCRIPTION, ASK_PHOTO, ASK_PHONE = range(6)

WELCOME = (
    "👋 Welcome to Liftuj — report an elevator problem in seconds.\n\n"
    "Scan the QR code on the poster inside your elevator, or type the 4-digit "
    "code printed under it."
)
CODE_NOT_FOUND = (
    "That code wasn't recognized. Please double-check the poster and type the "
    "4-digit code again, or /cancel."
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    # A poster QR opens t.me/<bot>?start=<code> — Telegram turns that into
    # "/start <code>" automatically, landing the elevator id straight in
    # context.args with nothing further for the resident to type.
    code = context.args[0].strip() if context.args else None
    if code:
        return await _lookup_and_greet(update, context, code)

    # No code — this is either a resident who opened the bot directly, or a
    # technician messaging it for the first time. Telegram gives no way to
    # push a message to someone who hasn't started a chat with the bot, so
    # this is also *when* an admin-entered @username actually gets linked to
    # a chat_id notifications can go to.
    username = update.effective_user.username if update.effective_user else None
    if username:
        try:
            linked = await link_technician(username, update.effective_chat.id)
        except ApiError:
            pass  # not a registered technician username — fall through below
        else:
            name = linked.get("full_name") or "there"
            await update.effective_message.reply_text(
                f"👋 Hi {name} — you're linked as a Liftuj technician.\n\n"
                "You'll get a message here whenever a ticket is assigned to you, "
                "with a button to mark yourself on-site once you arrive."
            )
            return ConversationHandler.END

    await update.effective_message.reply_text(WELCOME)
    return AWAITING_CODE


async def receive_code(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    code = (update.message.text or "").strip()
    return await _lookup_and_greet(update, context, code)


async def _lookup_and_greet(update: Update, context: ContextTypes.DEFAULT_TYPE, code: str) -> int:
    try:
        elevator = await lookup_elevator(code)
    except ApiError:
        await update.effective_message.reply_text(CODE_NOT_FOUND)
        return AWAITING_CODE

    context.user_data["elevator"] = elevator
    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "🚨 Someone is stuck — Emergency", callback_data="action:EMERGENCY"
                )
            ],
            [InlineKeyboardButton("🔧 Report an issue — Normal", callback_data="action:NORMAL")],
        ]
    )
    text = (
        f"📍 {elevator['building_name']}\n{elevator['building_address']}\n"
        f"🛗 {elevator['elevator_label']}\n\nWhat's going on?"
    )
    await update.effective_message.reply_text(text, reply_markup=keyboard)
    return CHOOSING_ACTION


async def choose_action(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    report_type = query.data.split(":", 1)[1]
    context.user_data["report_type"] = report_type

    if report_type == REPORT_TYPE_EMERGENCY:
        await query.edit_message_text("🚨 Emergency report — sending this now, no need to wait.")
        return await _submit(update, context)

    rows = [
        [InlineKeyboardButton(label, callback_data=f"issue:{value}")]
        for value, label in ISSUE_TYPES
    ]
    keyboard = InlineKeyboardMarkup(rows)
    await query.edit_message_text("What's wrong?", reply_markup=keyboard)
    return CHOOSING_ISSUE


async def choose_issue(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    value = query.data.split(":", 1)[1]
    context.user_data["issue_type"] = value
    await query.edit_message_text(
        "Tell me a bit more in a few words — what you noticed, how long it's been happening."
    )
    return TYPING_DESCRIPTION


async def receive_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if len(text) < 5:
        await update.message.reply_text(
            "Just a bit more detail, please — a short sentence is enough."
        )
        return TYPING_DESCRIPTION
    context.user_data["description"] = text
    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("Skip", callback_data="skip_photo")]])
    await update.message.reply_text(
        "You can send a photo of the issue, or skip this.", reply_markup=keyboard
    )
    return ASK_PHOTO


async def receive_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    photo = update.message.photo[-1]  # largest size Telegram offers
    tg_file = await photo.get_file()
    data = await tg_file.download_as_bytearray()
    context.user_data["photo"] = ("photo.jpg", bytes(data), "image/jpeg")
    return await _ask_phone(update, context)


async def skip_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    return await _ask_phone(update, context)


async def _ask_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("Skip", callback_data="skip_phone")]])
    await update.effective_message.reply_text(
        "Phone number for a callback? Optional — tap Skip if you'd rather not.",
        reply_markup=keyboard,
    )
    return ASK_PHONE


async def receive_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["phone"] = (update.message.text or "").strip()
    return await _submit(update, context)


async def skip_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    return await _submit(update, context)


async def _submit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    data = context.user_data
    elevator = data["elevator"]
    message = update.effective_message
    await message.reply_text("Sending your report…")
    try:
        ticket = await create_ticket(
            building_id=elevator["building_id"],
            elevator_id=elevator["elevator_id"],
            report_type=data["report_type"],
            issue_type=data.get("issue_type"),
            description=data.get("description", ""),
            reporter_phone=data.get("phone") or None,
            photo=data.get("photo"),
        )
    except ApiError as exc:
        logger.warning("Ticket submission failed: %s", exc.message)
        await message.reply_text(f"⚠️ {exc.message}\n\nYou can send /start to try again.")
        context.user_data.clear()
        return ConversationHandler.END

    track_url = f"{get_settings().portal_url}/reports/{ticket['id']}"
    lines = [f"✅ Report {ticket['public_number']} received.", f"Status: {ticket['status_label']}"]
    if ticket.get("assigned_technician_name"):
        lines.append(f"Technician: {ticket['assigned_technician_name']}")
    lines.append(f"Track it any time: {track_url}")
    await message.reply_text("\n".join(lines))
    context.user_data.clear()
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.effective_message.reply_text("Cancelled. Send /start to report a new issue.")
    return ConversationHandler.END


async def _nudge_to_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("Please tap one of the buttons above (or /cancel).")


async def tech_mark_on_site(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles the "✅ I've arrived" button on an assignment notification —
    see services/telegram_notify.py on the API side for where that message
    and button come from. Not part of the resident ConversationHandler above;
    registered as its own top-level handler (see build_technician_handlers)
    since it can arrive at any time, unrelated to whatever a resident
    reporting an issue happens to be doing in this same chat."""
    query = update.callback_query
    await query.answer()
    ticket_id = query.data.split(":", 2)[2]
    try:
        ticket = await mark_ticket_on_site(ticket_id, update.effective_chat.id)
    except ApiError as exc:
        await query.message.reply_text(f"⚠️ {exc.message}")
        return
    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton("✅ Mark resolved", callback_data=f"tech:resolve:{ticket_id}")]]
    )
    update_line = f"\n\n✅ On-site — {ticket['public_number']} is now {ticket['status_label']}."
    await query.edit_message_text((query.message.text or "") + update_line, reply_markup=keyboard)


async def tech_resolve(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles the "✅ Mark resolved" button tech_mark_on_site adds once a
    technician has checked in on-site."""
    query = update.callback_query
    await query.answer()
    ticket_id = query.data.split(":", 2)[2]
    try:
        ticket = await resolve_ticket(ticket_id, update.effective_chat.id)
    except ApiError as exc:
        await query.message.reply_text(f"⚠️ {exc.message}")
        return
    update_line = f"\n\n✅ Resolved — {ticket['public_number']} is now {ticket['status_label']}."
    await query.edit_message_text((query.message.text or "") + update_line, reply_markup=None)


def build_technician_handlers() -> list[CallbackQueryHandler]:
    return [
        CallbackQueryHandler(tech_mark_on_site, pattern=r"^tech:onsite:"),
        CallbackQueryHandler(tech_resolve, pattern=r"^tech:resolve:"),
    ]


def build_conversation_handler() -> ConversationHandler:
    text_only = filters.TEXT & ~filters.COMMAND
    return ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            AWAITING_CODE: [MessageHandler(text_only, receive_code)],
            CHOOSING_ACTION: [
                CallbackQueryHandler(choose_action, pattern="^action:"),
                MessageHandler(text_only, _nudge_to_buttons),
            ],
            CHOOSING_ISSUE: [
                CallbackQueryHandler(choose_issue, pattern="^issue:"),
                MessageHandler(text_only, _nudge_to_buttons),
            ],
            TYPING_DESCRIPTION: [MessageHandler(text_only, receive_description)],
            ASK_PHOTO: [
                MessageHandler(filters.PHOTO, receive_photo),
                CallbackQueryHandler(skip_photo, pattern="^skip_photo$"),
                MessageHandler(text_only, _nudge_to_buttons),
            ],
            ASK_PHONE: [
                MessageHandler(text_only, receive_phone),
                CallbackQueryHandler(skip_phone, pattern="^skip_phone$"),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel), CommandHandler("start", start)],
    )
