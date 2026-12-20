"""Conversation memory. Two kinds:
   1) short-term: the last few chat messages (sent to the LLM every turn)
   2) long-term: the Preferences object, saved to disk, so deal-breakers survive across turns AND sessions."""
import json
from pathlib import Path

from .schema import Preferences

STORE = Path("memory_store")


class Memory:
    def __init__(self, user_id: str, store_dir: Path = STORE, persist: bool = True):
        self.path = Path(store_dir) / f"{user_id}.json"
        self.persist = persist
        self.messages: list[dict] = []
        self.prefs = Preferences()
        if persist and self.path.exists():
            data = json.loads(self.path.read_text())
            self.messages = data.get("messages", [])
            self.prefs = Preferences.model_validate(data.get("prefs", {}))

    def add(self, role: str, content: str):
        self.messages.append({"role": role, "content": content})
        self.save()

    def window(self, n: int = 12) -> list[dict]:
        return self.messages[-n:]

    def update_prefs(self, **fields):
        """Lists are merged (union), scalars are overwritten. Re-validated every time."""
        data = self.prefs.model_dump()
        for key, val in fields.items():
            if val in (None, [], ""):
                continue
            data[key] = sorted(set(data[key]) | set(val)) if isinstance(data[key], list) else val
        self.prefs = Preferences.model_validate(data)
        self.save()

    def add_deal_breaker(self, item: str):
        self.update_prefs(deal_breakers=[item])

    def save(self):
        if self.persist:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps({"prefs": json.loads(self.prefs.model_dump_json()),
                                             "messages": self.messages[-40:]}, indent=2))
