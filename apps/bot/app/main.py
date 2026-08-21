from __future__ import annotations

import logging

from telegram.ext import Application

from app.config import get_settings
from app.handlers import build_conversation_handler, build_technician_handlers


def main() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    if not settings.telegram_bot_token:
        raise SystemExit(
            "TELEGRAM_BOT_TOKEN is not set — get one from @BotFather and put it in .env."
        )

    application = Application.builder().token(settings.telegram_bot_token).build()
    # Group -1 runs before the resident ConversationHandler's default group 0
    # — necessary because an *active* conversation in a chat swallows any
    # update that doesn't match its current state, even one meant for a
    # completely unrelated handler like these. Registering earlier guarantees
    # a technician's tap on an assignment notification always gets through,
    # regardless of whatever the resident report flow in that same chat is
    # doing (the same Telegram account can be both, and their callback data
    # prefixes ("tech:" vs "action:"/"issue:"/"skip_*") never overlap anyway).
    for handler in build_technician_handlers():
        application.add_handler(handler, group=-1)
    application.add_handler(build_conversation_handler())

    logging.getLogger(__name__).info("Liftuj bot starting (long polling)...")
    application.run_polling(allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    main()
