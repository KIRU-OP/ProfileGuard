import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
MONGO_URI = os.getenv("MONGO_URI", "").strip()
MONGO_DB = os.getenv("MONGO_DB", "profileguard").strip() or "profileguard"
MUTE_MINUTES = max(1, min(10080, int(os.getenv("MUTE_MINUTES", "60"))))
LOG_CHAT_ID_RAW = os.getenv("LOG_CHAT_ID", "").strip()
LOG_CHAT_ID = int(LOG_CHAT_ID_RAW) if LOG_CHAT_ID_RAW else None
FLOOD_LIMIT = max(3, min(20, int(os.getenv("FLOOD_LIMIT", "5"))))
FLOOD_WINDOW = max(5, min(300, int(os.getenv("FLOOD_WINDOW", "15"))))
