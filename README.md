# ProfileGuard

A Python 3 Telegram group moderation bot designed for VPS deployment.

## Current features

- Polling-based Telegram Bot API integration.
- Monitors messages from existing members and new members while the bot is running.
- Deletes messages matching explicit English, Hindi and Hinglish promotional-invitation patterns.
- Temporarily mutes users for high-confidence matches.
- Sends moderation reports to the group or an optional log chat.
- Admin-only `/scan` command reports basic Telegram Bot API profile fields.
- Normal greetings such as `hi`, `hello` and `hey` are not spam.

## Important Telegram API limits

- The Bot API does not provide a method to enumerate every existing group member. It cannot perform a guaranteed historical bulk scan of all members.
- The Bot API does not expose ordinary users' bio text.
- Getting a profile photo is not the same as classifying its contents. This release does not claim to detect inappropriate imagery.
- ProfileGuard does not automatically punish a member based on appearance, identity or an uncertain image classification.

## Requirements

- Python 3.12+
- A Telegram bot token from [@BotFather](https://t.me/BotFather)
- Bot administrator permissions to delete messages and restrict members
- Group privacy mode disabled through BotFather so the bot can receive ordinary group messages

## VPS deployment with Docker

```bash
git clone https://github.com/KIRU-OP/ProfileGuard.git
cd ProfileGuard
cp .env.example .env
nano .env
docker compose up -d --build
docker compose logs -f
```

Set `BOT_TOKEN` in `.env`. Never commit this file or share your token.

## Run without Docker

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env, then:
python bot.py
```

## Commands

- `/start` — bot welcome/status
- `/help` — usage help
- `/status` — runtime moderation status
- Reply to a member's message with `/scan` — basic profile report (admins only)

## Permissions

Grant the bot:
- Delete messages
- Ban users (Telegram uses this permission for restricting/muting members)

Do not grant unnecessary permissions.

## Configuration

| Variable | Description | Default |
|---|---|---|
| `BOT_TOKEN` | BotFather token | required |
| `MUTE_MINUTES` | Temporary mute duration | `60` |
| `LOG_CHAT_ID` | Optional moderation log chat ID | group itself |

## Safety and false positives

The detector intentionally uses a small list of explicit promotional phrases. Ambiguous phrases are deleted for review but do not trigger a mute. Review and tune the phrase list for your community before production use.
