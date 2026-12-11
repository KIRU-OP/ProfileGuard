from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from telegram import ChatPermissions, Update
from telegram.constants import ChatMemberStatus
from telegram.ext import (
    Application, ApplicationBuilder, CommandHandler, ContextTypes,
    MessageHandler, filters,
)

from config import BOT_TOKEN, MUTE_MINUTES, LOG_CHAT_ID
from moderation.detector import inspect_text
from moderation.store import ModerationStore

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("profileguard")
store = ModerationStore()


async def is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int) -> bool:
    chat = update.effective_chat
    if not chat:
        return False
    try:
        member = await context.bot.get_chat_member(chat.id, user_id)
        return member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER)
    except Exception:
        return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "🛡 ProfileGuard is online.\n"
        "I monitor group messages for clear promotional spam.\n\n"
        "/help — commands\n/status — moderation status\n"
        "Reply to a member's message with /scan for a basic profile report."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "Admin commands:\n"
        "/status — show bot status\n"
        "/scan — reply to a user's message to inspect available public profile fields\n\n"
        "The bot deletes high-confidence promotional spam and applies a temporary mute. "
        "Normal greetings such as hi/hello are allowed."
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    if not chat:
        return
    await update.effective_message.reply_text(
        f"🛡 ProfileGuard active\nChat: {chat.title or chat.id}\n"
        f"Temporary mute: {MUTE_MINUTES} minutes\n"
        "Message moderation: enabled\n"
        "Bulk historical member scan: not available through the Bot API."
    )


async def scan(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if not message or not message.reply_to_message:
        await message.reply_text("Reply to a member's message with /scan.")
        return
    if not await is_admin(update, context, update.effective_user.id):
        await message.reply_text("Only group admins can use /scan.")
        return

    target = message.reply_to_message.from_user
    if not target:
        await message.reply_text("User information is unavailable.")
        return

    try:
        photos = await context.bot.get_user_profile_photos(target.id, limit=1)
        dp = "Photo available" if photos.total_count else "No profile photo"
        await message.reply_text(
            "🔎 Basic profile report\n"
            f"Name: {target.full_name}\n"
            f"User ID: {target.id}\n"
            f"Username: @{target.username or 'not set'}\n"
            f"Profile photo: {dp}\n\n"
            "Note: Bot API does not expose ordinary users' bio text, and photo availability "
            "does not mean the image has been classified."
        )
    except Exception as exc:
        log.exception("Profile scan failed")
        await message.reply_text(f"Could not fetch profile data: {exc}")


async def moderate(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    chat = update.effective_chat
    user = update.effective_user
    if not message or not chat or not user or user.is_bot:
        return
    if await is_admin(update, context, user.id):
        return

    content = message.text or message.caption or ""
    decision = inspect_text(content)
    if not decision.flagged:
        return

    try:
        await message.delete()
    except Exception:
        log.warning("Could not delete message in chat %s", chat.id, exc_info=True)
        return

    # A single explicit high-confidence promotion is muted; ambiguous signals are logged only.
    if decision.should_mute:
        until = datetime.now(timezone.utc) + timedelta(minutes=MUTE_MINUTES)
        try:
            await context.bot.restrict_chat_member(
                chat_id=chat.id,
                user_id=user.id,
                permissions=ChatPermissions.no_permissions(),
                until_date=until,
            )
            action = f"message deleted; member muted for {MUTE_MINUTES} minutes"
        except Exception:
            log.exception("Mute failed for user %s", user.id)
            action = "message deleted; mute failed (check bot permissions)"
    else:
        action = "message deleted; admin review recommended"

    report = (
        "🛡 ProfileGuard moderation\n"
        f"User: {user.full_name} (ID: {user.id})\n"
        f"Reason: {decision.reason}\n"
        f"Action: {action}"
    )
    log.info("Moderation: chat=%s user=%s reason=%s action=%s",
             chat.id, user.id, decision.reason, action)
    try:
        await context.bot.send_message(
            chat_id=LOG_CHAT_ID if LOG_CHAT_ID else chat.id,
            text=report,
        )
    except Exception:
        log.exception("Could not send moderation report")


async def new_members(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if not message:
        return
    for member in message.new_chat_members:
        if not member.is_bot:
            log.info("New member joined chat=%s user=%s", update.effective_chat.id, member.id)


async def post_init(application: Application) -> None:
    log.info("ProfileGuard started")


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is missing. Configure your .env file.")
    application = (
        ApplicationBuilder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .build()
    )
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("status", status))
    application.add_handler(CommandHandler("scan", scan))
    application.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, new_members))
    application.add_handler(
        MessageHandler((filters.TEXT | filters.CAPTION) & ~filters.COMMAND, moderate)
    )
    log.info("Starting polling")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
