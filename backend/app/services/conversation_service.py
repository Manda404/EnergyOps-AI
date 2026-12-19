from datetime import UTC, datetime
from uuid import uuid4

from pymongo import MongoClient
from pymongo.errors import PyMongoError, ServerSelectionTimeoutError

from backend.app.core.settings import get_settings


class ConversationService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._memory: dict[str, list[dict]] = {}
        self._client: MongoClient | None = None
        try:
            self._client = MongoClient(self.settings.mongodb_uri, serverSelectionTimeoutMS=300)
            self._client.admin.command("ping")
        except (PyMongoError, ServerSelectionTimeoutError):
            self._client = None

    def create_id(self) -> str:
        return uuid4().hex

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        metadata: dict | None = None,
    ) -> None:
        payload = {
            "role": role,
            "content": content,
            "metadata": metadata or {},
            "timestamp": datetime.now(UTC),
        }
        if self._client:
            collection = self._client[self.settings.mongodb_db]["conversations"]
            collection.update_one(
                {"conversation_id": conversation_id},
                {
                    "$setOnInsert": {
                        "conversation_id": conversation_id,
                        "created_at": datetime.now(UTC),
                    },
                    "$set": {"updated_at": datetime.now(UTC)},
                    "$push": {"messages": payload},
                },
                upsert=True,
            )
            return
        self._memory.setdefault(conversation_id, []).append(payload)

    def list_conversations(self) -> list[dict]:
        if self._client:
            docs = self._client[self.settings.mongodb_db]["conversations"].find({}, {"_id": 0})
            return list(docs)
        return [
            {"conversation_id": conversation_id, "messages": messages}
            for conversation_id, messages in self._memory.items()
        ]

    def get_conversation(self, conversation_id: str) -> dict | None:
        if self._client:
            return self._client[self.settings.mongodb_db]["conversations"].find_one(
                {"conversation_id": conversation_id}, {"_id": 0}
            )
        messages = self._memory.get(conversation_id)
        return {"conversation_id": conversation_id, "messages": messages} if messages else None

    def add_feedback(self, conversation_id: str, feedback: dict) -> None:
        feedback["timestamp"] = datetime.now(UTC)
        if self._client:
            self._client[self.settings.mongodb_db]["conversations"].update_one(
                {"conversation_id": conversation_id}, {"$push": {"feedback": feedback}}, upsert=True
            )
            return
        self._memory.setdefault(conversation_id, []).append(
            {"role": "feedback", "content": "", "metadata": feedback}
        )

    def feedback_stats(self) -> dict[str, int]:
        """Count answers rated resolved or not; a later rating of the same answer wins."""
        if self._client:
            docs = self._client[self.settings.mongodb_db]["conversations"].find(
                {"feedback": {"$exists": True}}, {"_id": 0, "conversation_id": 1, "feedback": 1}
            )
            entries = [(doc["conversation_id"], item) for doc in docs for item in doc["feedback"]]
        else:
            entries = [
                (conversation_id, message["metadata"])
                for conversation_id, messages in self._memory.items()
                for message in messages
                if message.get("role") == "feedback"
            ]
        latest = {(cid, item.get("message_id")): item["rating"] for cid, item in entries}
        resolved = sum(rating == "positive" for rating in latest.values())
        return {"resolved": resolved, "unresolved": len(latest) - resolved}
