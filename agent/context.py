import os
from dataclasses import dataclass, field, replace
from datetime import datetime, time
from typing import Any

from .utils import Utils

CONTEXT_PATH = "context.json"


@dataclass(frozen=True)
class Signal:
    type: str
    note: str


@dataclass(frozen=True)
class QuietHours:
    start: time
    end: time

    def contains(self, moment: time) -> bool:
        """Start is inclusive, end exclusive. Handles ranges over midnight (22:00-07:00)."""
        if self.start <= self.end:
            return self.start <= moment < self.end
        return moment >= self.start or moment < self.end


@dataclass(frozen=True)
class ContextData:
    now: datetime
    quiet_hours: QuietHours
    home: str
    signals: list[Signal] = field(default_factory=list)

    @staticmethod
    def from_json(data: dict[str, Any]) -> "ContextData":
        quiet_hours = data["quiet_hours"]
        if len(quiet_hours) != 2:
            raise ValueError(
                f"quiet_hours must contain a start and an end time: {quiet_hours}"
            )

        return ContextData(
            now=datetime.fromisoformat(data["now"]),
            quiet_hours=QuietHours(
                start=Utils.parse_time(quiet_hours[0]),
                end=Utils.parse_time(quiet_hours[1]),
            ),
            home=data["home"],
            signals=[
                Signal(type=signal["type"], note=signal["note"])
                for signal in data.get("signals", [])
            ],
        )

    def is_quiet_time(self) -> bool:
        return self.quiet_hours.contains(self.now.time())

    def to_json(self) -> dict[str, Any]:
        """Return the context in the same format as context.json."""
        return {
            "now": self.now.isoformat(timespec="minutes"),
            "quiet_hours": [
                self.quiet_hours.start.strftime("%H:%M"),
                self.quiet_hours.end.strftime("%H:%M"),
            ],
            "home": self.home,
            "signals": [
                {"type": signal.type, "note": signal.note} for signal in self.signals
            ],
        }

    def to_prompt(self) -> str:
        """Describe the context for the system prompt."""
        lines = [
            f"Current date and time: {self.now.strftime('%Y-%m-%d %H:%M')}",
            f"Home city: {self.home}",
            f"Quiet hours: {self.quiet_hours.start.strftime('%H:%M')} "
            f"to {self.quiet_hours.end.strftime('%H:%M')}",
        ]
        if self.signals:
            lines.append("Signals:")
            lines.extend(f"- {signal.type}: {signal.note}" for signal in self.signals)
        else:
            lines.append("Signals: none")
        return "\n".join(lines)


class Context:
    @staticmethod
    def fetch() -> ContextData:
        """Fetch {DATA_BASE_URL}/context.json and parse it.

        If the NOW environment variable is set, it overrides the returned "now".
        """
        context = ContextData.from_json(Utils.fetch_json_from_base_url(CONTEXT_PATH))

        now_override = os.environ.get("NOW", "").strip()
        if now_override:
            try:
                now = datetime.fromisoformat(now_override)
            except ValueError:
                raise ValueError(
                    f"NOW must be an ISO date and time like 2026-10-29T07:20 "
                    f"(got: {now_override!r})"
                ) from None
            context = replace(context, now=now)

        return context
