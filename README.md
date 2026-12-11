# ProfileGuard

A production-oriented Telegram group moderation bot built with Python 3.12 and the official Telegram Bot API.

## Features

- Live monitoring of group text and captions, including messages from members who were already in the group when the bot was added.
- Explicit promotional spam detection in English, Hindi and Devanagari phrases.
- Automatic deletion of high-confidence promotional messages and configurable temporary mute.
- Repeated-identical-message flood control (threshold/window configurable).
- SQLite persistence for moderation strikes and per-chat allowlists.
- Admin commands to inspect/reset strikes and exempt members.
- Moderation audit reports to the group or a configured log chat.
- Docker image, Compose deployment, non-root runtime and restart policy.

Normal greetings such as hi, hello and hey are not spam. Ambiguous promotional language is not automatically muted.

## Telegram API boundaries

The Bot API cannot enumerate every historical group member, expose ordinary users' bio text, or classify a profile photo by itself. This project does not pretend otherwise. The `/scan` command reports only fields actually available from the Bot API. DP image classification and bio checks require a separately selected, authorized analysis integration and are not enabled in this build.

## Setup

Create a bot with @BotFather, disable privacy mode if it should read ordinary group messages, add it as an administrator, and grant only the permissions it needs:
- Delete messages
- Ban users (required by Telegram to restrict/mute members)

Copy `.env.example` to `.env` and set `BOT_TOKEN`. Never commit `.env`.

## VPS with Docker

```bash
git clone https://github.com/KIRU-OP/ProfileGuard.git
cd ProfileGuard
cp .env.example .env
nano .env
docker compose up -d --build
docker compose logs -f
```

SQLite data is stored under `data/` and is persisted on the host by the Compose bind mount. Back up this directory.

## Run directly

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env, then:
python bot.py
```

## Commands

- `/start`, `/help`, `/status`
- Reply to a member's message with `/scan`
- Reply with `/allow` or `/unallow` to manage the allowlist
- Reply with `/strikes` or `/resetstrikes` to inspect/reset strikes

## Configuration

| Variable | Default | Purpose |
|---|---:|---|
| `BOT_TOKEN` | required | BotFather token |
| `MUTE_MINUTES` | 60 | Temporary mute duration |
| `LOG_CHAT_ID` | group | Optional moderation log destination |
| `FLOOD_LIMIT` | 5 | Repeated identical messages before action |
| `FLOOD_WINDOW` | 15 | Flood window in seconds |

## Operational notes

- Add the bot as an admin in each group where it moderates.
- Existing members' new messages are monitored after startup; a complete scan of old members is not available through the Bot API.
- Review detector phrases against your community before enabling automatic moderation in a large group.
- Use a persistent volume for `data/`; otherwise strikes and allowlists can be lost when the container is recreated.
