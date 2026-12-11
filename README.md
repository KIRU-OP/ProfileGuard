# ProfileGuard

A Telegram group moderation bot built with Python 3.12, the official Telegram Bot API, and MongoDB.

## Features

- Live monitoring of group text and captions, including messages from existing members after the bot is added.
- English and Hindi promotional phrase detection with Unicode/zero-width character normalization.
- Automatic deletion and temporary mute for explicit promotional invitations.
- Suspicious/ambiguous profile pitches, reward claims and Telegram links are flagged for admin review, not automatically muted.
- Repeated-identical-message flood control with configurable threshold and time window.
- MongoDB persistence for strikes and per-chat allowlists.
- Admin commands for profile-field availability, strike inspection/reset and allowlist management.
- Docker deployment with a persistent MongoDB data volume.

Normal greetings are allowed. A URL by itself is not treated as spam.

## Telegram API boundaries

The Bot API cannot enumerate every historical group member or expose ordinary users' bio text. It can provide limited profile information and profile-photo file access, but this bot does not classify image contents. /scan reports only fields actually available. DP classification and bio scanning are not enabled.

## Setup

Create a bot with @BotFather, disable privacy mode if it should read ordinary group messages, add it as a group administrator, and grant:
- Delete messages
- Ban users (Telegram requires this permission to restrict/mute members)

Copy .env.example to .env and set BOT_TOKEN. Docker Compose starts a private MongoDB 7 service automatically; no Atlas account or external MongoDB URI is needed for this deployment. The database is stored in the named Docker volume mongodb_data. Do not publish the MongoDB port to the internet.

For an external MongoDB server instead, set MONGO_URI to its connection URI in .env. Never commit .env.

## VPS with Docker

    git clone https://github.com/KIRU-OP/ProfileGuard.git
    cd ProfileGuard
    cp .env.example .env
    nano .env
    docker compose up -d --build
    docker compose logs -f

To check both services:

    docker compose ps
    docker compose logs --tail=100 mongodb profileguard

The MongoDB data survives normal container recreation because it is stored in mongodb_data. To remove the database permanently, you would have to explicitly delete that volume; do not run `docker compose down -v` unless you intend to erase it.

## Run directly

    python3.12 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env
    # For a local non-Docker run, set MONGO_URI to your reachable MongoDB server.
    python bot.py

## Commands

- /start, /help, /status
- Reply to a member's message with /scan
- Reply with /allow or /unallow
- Reply with /strikes or /resetstrikes

Target-management commands also accept a numeric Telegram user ID, for example /allow 123456789.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| BOT_TOKEN | required | BotFather token |
| MONGO_URI | mongodb://mongodb:27017/ | MongoDB connection URI for Docker Compose |
| MONGO_DB | profileguard | MongoDB database name |
| MUTE_MINUTES | 60 | Temporary mute duration (1–10080) |
| LOG_CHAT_ID | empty | Optional moderation log destination |
| FLOOD_LIMIT | 5 | Repeated identical messages threshold (3–20) |
| FLOOD_WINDOW | 15 | Flood window in seconds (5–300) |

## Operational notes

- Bot must be admin in every moderated group.
- Existing members' new messages are monitored; complete historical member scanning is not available through the Bot API.
- Link/reward/profile signals are review-only to reduce false positives.
- Existing SQLite data, if any, is not migrated automatically; export/import it separately before switching if you need to preserve old strikes and allowlists.
- MongoDB is not exposed on a host port in the Compose configuration.
- Verify CI and test in a private group before production use.
