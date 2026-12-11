from __future__ import annotations

import logging
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from time import monotonic

from telegram import ChatPermissions, Update
from telegram.constants import ChatMemberStatus
from telegram.error import TelegramError
from telegram.ext import (
    Application, ApplicationBuilder, CommandHandler, ContextTypes,
    MessageHandler, filters,
)

from config import BOT_TOKEN, MUTE_MINUTES, LOG_CHAT_ID, FLOOD_LIMIT, FLOOD_WINDOW
from moderation.detector import inspect_text, is_flood_candidate
from moderation.store import ModerationStore

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("profileguard")
store = ModerationStore()
recent_messages: dict[tuple[int, int], deque] = defaultdict(deque)


async def is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int) -> bool:
    chat = update.effective_chat
    if not chat:
        return False
    try:
        member = await context.bot.get_chat_member(chat.id, user_id)
        return member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER)
    except TelegramError:
        return False


async def admin_required(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    if not update.effective_chat or not update.effective_user:
        return False
    if await is_admin(update, context, update.effective_user.id):
        return True
    await update.effective_message.reply_text("Only group admins can use this command.")
    return False


async def send_log(context, chat_id: int, text: str) -> None:
    try:
        await context.bot.send_message(chat_id=LOG_CHAT_ID or chat_id, text=text)
    except TelegramError:
        log.exception("Could not send moderation report")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "🛡 ProfileGuard is online.\n"
        "/help — commands | /status — status\n"
        "Reply to a member's message with /scan for available profile fields."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "Admin commands:\\n"
        "/status — status\\n"
        "/scan [@username|user_id] — inspect available profile fields\\n"
        "/allow [@username|user_id] — add to allowlist\\n"
        "/unallow [@username|user_id] — remove from allowlist\\n"
        "/strikes [@username|user_id] — view strikes\\n"
        "/resetstrikes [@username|user_id] — clear strikes\\n"
        "You can also reply to a member with any target command.\\n\\n"
        "The bot removes clear promotional spam and applies a temporary mute. "
        "Normal greetings are allowed."
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    if not chat:
        return
    await update.effective_message.reply_text(
        f"🛡 ProfileGuard active\nChat: {chat.title or chat.id}\n"
        f"Temporary mute: {MUTE_MINUTES} minutes\n"
        f"Flood threshold: {FLOOD_LIMIT} messages / {FLOOD_WINDOW} seconds\n"
        "Persistent strikes and allowlist: enabled\n"
        "Historical member enumeration and bio reading: not provided by Bot API."
    )



async def resolve_target(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Resolve target from a reply or a command argument (@username/user_id)."""
    message = update.effective_message
    if message and message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user
    if not context.args:
        return None
    raw = context.args[0].strip()
    try:
        if raw.lstrip("-").isdigit():
            return await context.bot.get_chat(int(raw))
        if raw.startswith("@"):
            return await context.bot.get_chat(raw)
    except TelegramError:
        return None
    return None


async def scan(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if not message or not await admin_required(update, context):
        return
    target = await resolve_target(update, context)
    if not target:
        await message.reply_text("Use /scan as a reply, or /scan @username or /scan user_id.")
        return
    try:
        photos = await context.bot.get_user_profile_photos(target.id, limit=1)
        await message.reply_text(
            "🔎 Basic profile report\\n"
            f"Name: {target.full_name}\\nUser ID: {target.id}\\n"
            f"Username: @{target.username or 'not set'}\\n"
            f"Profile photo: {'available' if photos.total_count else 'not set'}\\n\\n"
            "Telegram Bot API does not provide ordinary users' bio text. "
            "A channel link in a bio therefore cannot be detected or auto-allowlisted."
        )
    except TelegramError as exc:
        await message.reply_text(f"Profile lookup failed: {exc}")


async def allow_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await admin_required(update, context):
        return
    target = await resolve_target(update, context)
    if not target:
        await update.effective_message.reply_text(
            "Use /allow as a reply, or /allow @username or /allow user_id."
        )
        return
    store.allow(update.effective_chat.id, target.id, update.effective_user.id)
    await update.effective_message.reply_text(f"✅ {target.full_name} added to this group's allowlist.")


async def unallow_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await admin_required(update, context):
        return
    target = await resolve_target(update, context)
    if not target:
        await update.effective_message.reply_text(
            "Use /unallow as a reply, or /unallow @username or /unallow user_id."
        )
        return
    store.unallow(update.effective_chat.id, target.id)
    await update.effective_message.reply_text(f"✅ Allowlist exemption removed for {target.full_name}.")


async def strikes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await admin_required(update, context):
        return
    target = await resolve_target(update, context)
    if not target:
        await update.effective_message.reply_text(
            "Use /strikes as a reply, or /strikes @username or /strikes user_id."
        )
        return
    count = store.strikes(update.effective_chat.id, target.id)
    await update.effective_message.reply_text(f"⚠️ {target.full_name}: {count} strike(s).")


async def reset_strikes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await admin_required(update, context):
        return
    target = await resolve_target(update, context)
    if not target:
        await update.effective_message.reply_text(
            "Use /resetstrikes as a reply, or /resetstrikes @username or /resetstrikes user_id."
        )
        return
    store.reset_strikes(update.effective_chat.id, target.id)
    await update.effective_message.reply_text(f"✅ Strike history reset for {target.full_name}.")


async def moderate(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message, chat, user = update.effective_message, update.effective_chat, update.effective_user
    if not message or not chat or not user or user.is_bot:
        return
    if await is_admin(update, context, user.id) or store.is_allowed(chat.id, user.id):
        return

    content = message.text or message.caption or ""
    decision = inspect_text(content)
    reason = decision.reason
    should_mute = decision.should_mute

    # Repeated-message flood control; one ordinary message is never enough to mute.
    if not decision.flagged and is_flood_candidate(content):
        key = (chat.id, user.id)
        now = monotonic()
        queue = recent_messages[key]
        while queue and now - queue[0][0] > FLOOD_WINDOW:
            queue.popleft()
        normalized = " ".join(content.casefold().split())
        if normalized:
            queue.append((now, normalized))
        repeated = sum(1 for _, value in queue if value == normalized)
        if repeated >= FLOOD_LIMIT:
            decision_reason = "repeated identical messages (flood)"
            reason = decision_reason
            should_mute = True
        else:
            return
    elif not decision.flagged:
        return

    try:
        await message.delete()
    except TelegramError:
        log.warning("Could not delete message chat=%s", chat.id, exc_info=True)
        return

    strike_count = store.add_strike(chat.id, user.id, reason or "spam")
    action = "message deleted"
    if should_mute:
        try:
            until = datetime.now(timezone.utc) + timedelta(minutes=MUTE_MINUTES)
            await context.bot.restrict_chat_member(
                chat_id=chat.id,
                user_id=user.id,
                permissions=ChatPermissions(can_send_messages=False),
                until_date=until,
            )
            action += f"; muted for {MUTE_MINUTES} minutes"
        except TelegramError:
            log.exception("Mute failed for user=%s", user.id)
            action += "; mute failed (check bot permissions)"
    else:
        action += "; admin review recommended"

    await send_log(
        context, chat.id,
        "🛡 ProfileGuard moderation\n"
        f"User: {user.full_name} (ID: {user.id})\n"
        f"Reason: {reason}\nStrikes: {strike_count}\nAction: {action}",
    )


async def new_members(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if not message:
        return
    for member in message.new_chat_members:
        if not member.is_bot:
            log.info("New member chat=%s user=%s", update.effective_chat.id, member.id)


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is missing. Configure your .env file.")
    app: Application = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("scan", scan))
    app.add_handler(CommandHandler("allow", allow_user))
    app.add_handler(CommandHandler("unallow", unallow_user))
    app.add_handler(CommandHandler("strikes", strikes))
    app.add_handler(CommandHandler("resetstrikes", reset_strikes))
    app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, new_members))
    app.add_handler(MessageHandler((filters.TEXT | filters.CAPTION) & ~filters.COMMAND, moderate))
    log.info("ProfileGuard starting")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
