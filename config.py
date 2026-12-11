import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
MUTE_MINUTES = max(1, int(os.getenv("MUTE_MINUTES", "60")))
LOG_CHAT_ID_RAW = os.getenv("LOG_CHAT_ID", "").strip()
LOG_CHAT_ID = int(LOG_CHAT_ID_RAW) if LOG_CHAT_ID_RAW else None
