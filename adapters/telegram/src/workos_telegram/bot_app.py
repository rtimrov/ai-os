"""Thin polling shell. Policy and inbox writes live in ``service``."""

from __future__ import annotations

import logging
import sys

from workos.capture import CaptureError
from workos_telegram.config import load_settings
from workos_telegram.mapping import operation_for_close, operation_for_command
from workos_telegram.notify_server import make_notify_server
from workos_telegram.service import handle_capture

logger = logging.getLogger(__name__)

HELP = """Work OS capture

/note /idea /task /prompt /done /q
Plain text is stored as a note.
/close day and /close week record a workflow request.
/help
"""


def _delivery_id(update: object) -> int:
    value = getattr(update, "update_id", None)
    if isinstance(value, int) and value >= 0:
        return value
    raise CaptureError("missing delivery id")


def build_and_run() -> int:
    from telegram.ext import Application, CommandHandler, MessageHandler, filters

    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass

    try:
        settings = load_settings()
    except CaptureError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    def send_notification(text: str) -> None:
        from workos_telegram.outbound import send_message

        send_message(settings.bot_token, settings.allowed_user_ids, text)

    if settings.notify_token:
        server = make_notify_server(
            settings.notify_token,
            send_notification,
            host="0.0.0.0",
            port=settings.notify_port,
        )
        import threading

        threading.Thread(target=server.serve_forever, name="notify", daemon=True).start()

    async def start(update, context) -> None:
        user = update.effective_user
        user_id = user.id if user else "unknown"
        await update.effective_message.reply_text(
            f"Your user id is {user_id}.\nSet TELEGRAM_ALLOWED_USER_IDS before capturing.\n\n{HELP}"
        )

    async def help_command(update, context) -> None:
        user = update.effective_user
        from workos_telegram.auth import is_allowed

        if not is_allowed(user.id if user else None, settings.allowed_user_ids):
            await update.effective_message.reply_text("Unauthorized.")
            return
        await update.effective_message.reply_text(HELP)

    async def tagged(update, context) -> None:
        command = update.message.text.split(maxsplit=1)[0]
        try:
            operation = operation_for_command(command)
            text = " ".join(context.args) if context.args else ""
            result = handle_capture(
                settings.vault,
                user_id=update.effective_user.id if update.effective_user else None,
                allowed_user_ids=settings.allowed_user_ids,
                operation=operation,
                text=text,
                delivery_id=_delivery_id(update),
                git_sync=settings.git_sync,
                author_name=settings.git_user_name,
                author_email=settings.git_user_email,
            )
        except CaptureError as exc:
            await update.effective_message.reply_text(str(exc))
            return
        await update.effective_message.reply_text(result.reply)

    async def close_command(update, context) -> None:
        argument = context.args[0] if context.args else None
        result = handle_capture(
            settings.vault,
            user_id=update.effective_user.id if update.effective_user else None,
            allowed_user_ids=settings.allowed_user_ids,
            operation=operation_for_close(argument),
            text="",
            delivery_id=_delivery_id(update),
            git_sync=settings.git_sync,
            author_name=settings.git_user_name,
            author_email=settings.git_user_email,
            trigger_url=settings.trigger_url,
            trigger_token=settings.trigger_token,
        )
        await update.effective_message.reply_text(result.reply)

    async def plain(update, context) -> None:
        result = handle_capture(
            settings.vault,
            user_id=update.effective_user.id if update.effective_user else None,
            allowed_user_ids=settings.allowed_user_ids,
            operation="note",
            text=update.message.text or "",
            delivery_id=_delivery_id(update),
            git_sync=settings.git_sync,
            author_name=settings.git_user_name,
            author_email=settings.git_user_email,
        )
        await update.effective_message.reply_text(result.reply)

    application = Application.builder().token(settings.bot_token).build()
    for name in ("note", "idea", "task", "prompt", "done", "q"):
        application.add_handler(CommandHandler(name, tagged))
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("close", close_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, plain))
    logger.info("reference adapter polling vault %s", settings.vault)
    application.run_polling(allowed_updates=["message"], drop_pending_updates=True)
    return 0


def run() -> int:
    logging.basicConfig(level=logging.INFO)
    try:
        return build_and_run()
    except ImportError as exc:
        print(
            "The reference adapter needs python-telegram-bot and python-dotenv. "
            f"Import failed: {exc}",
            file=sys.stderr,
        )
        return 1
