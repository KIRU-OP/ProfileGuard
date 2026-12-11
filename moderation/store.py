"""MongoDB-backed persistence for strikes and per-chat allowlists."""

from threading import RLock

from pymongo import MongoClient, ReturnDocument
from pymongo.errors import PyMongoError

from config import MONGO_DB, MONGO_URI


class ModerationStore:
    def __init__(self):
        if not MONGO_URI:
            raise RuntimeError(
                "MONGO_URI is missing. Configure MongoDB in your .env file."
            )

        self.lock = RLock()
        try:
            self.client = MongoClient(
                MONGO_URI,
                serverSelectionTimeoutMS=10000,
                connectTimeoutMS=10000,
                appname="ProfileGuard",
            )
            self.client.admin.command("ping")
            database = self.client[MONGO_DB]
            self.strike_collection = database["strikes"]
            self.allowlist_collection = database["allowlist"]
            self.strike_collection.create_index(
                [("chat_id", 1), ("user_id", 1)], unique=True
            )
            self.allowlist_collection.create_index(
                [("chat_id", 1), ("user_id", 1)], unique=True
            )
        except PyMongoError as exc:
            raise RuntimeError(
                "Could not connect to MongoDB. Check MONGO_URI, network access, "
                "and database credentials."
            ) from exc

    def add_strike(self, chat_id: int, user_id: int, reason: str) -> int:
        with self.lock:
            document = self.strike_collection.find_one_and_update(
                {"chat_id": chat_id, "user_id": user_id},
                {
                    "$inc": {"count": 1},
                    "$set": {"last_reason": reason[:250]},
                    "$setOnInsert": {
                        "chat_id": chat_id,
                        "user_id": user_id,
                    },
                },
                upsert=True,
                return_document=ReturnDocument.AFTER,
            )
            return int(document["count"])

    def strikes(self, chat_id: int, user_id: int) -> int:
        document = self.strike_collection.find_one(
            {"chat_id": chat_id, "user_id": user_id},
            {"count": 1},
        )
        return int(document["count"]) if document else 0

    def reset_strikes(self, chat_id: int, user_id: int) -> None:
        self.strike_collection.delete_one(
            {"chat_id": chat_id, "user_id": user_id}
        )

    def allow(self, chat_id: int, user_id: int, added_by: int) -> None:
        self.allowlist_collection.update_one(
            {"chat_id": chat_id, "user_id": user_id},
            {"$set": {"added_by": added_by}},
            upsert=True,
        )

    def unallow(self, chat_id: int, user_id: int) -> None:
        self.allowlist_collection.delete_one(
            {"chat_id": chat_id, "user_id": user_id}
        )

    def is_allowed(self, chat_id: int, user_id: int) -> bool:
        return self.allowlist_collection.find_one(
            {"chat_id": chat_id, "user_id": user_id},
            {"_id": 1},
        ) is not None

    def close(self) -> None:
        self.client.close()
