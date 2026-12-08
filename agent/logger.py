import json
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4


class Event(str, Enum):
    CONTEXT = "context"
    USER_TASK = "user_task"
    TRIGGER_SIGNAL = "trigger_signal"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    APPROVAL_REQUEST = "approval_request"
    APPROVAL_GRANTED = "approval_granted"
    APPROVAL_DENIED = "approval_denied"
    FINAL = "final"
    ERROR = "error"


class Logger:
    def __init__(self, condition: str, model: Optional[str]) -> None:
        self.run_id = str(uuid4())
        self.model = model
        self.condition = condition
        log_directory = Path(__file__).resolve().parent.parent / "log"
        log_directory.mkdir(parents=True, exist_ok=True)
        log_date = datetime.now(timezone.utc).date().isoformat()
        self.log_file = log_directory / f"{log_date}.jsonl"

    def get_log_file_name(self) -> str:
        return str(self.log_file)

    def log_event(
        self,
        event: Event,
        tool: Optional[str] = None,
        args: Optional[Any] = None,
        ok: bool = True,
        duration_ms: Optional[float] = None,
    ) -> None:

        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "run_id": self.run_id,
            "event": event.value,
            "tool": tool,
            "args": args,
            "ok": ok,
            "model": self.model,
            "condition": self.condition,
            "duration_ms": duration_ms,
        }
        with self.log_file.open("a", encoding="utf-8") as log_file:
            log_file.write(json.dumps(entry) + "\n")
