import json
from pathlib import Path
from typing import Any, Dict

from ..logger import Event, Logger
from ..utils import Utils
from .tool import Tool

CALENDAR_FILE = Path(__file__).resolve().parent.parent.parent / "var" / "calendar.jsonl"


class WriteCalendar(Tool):
    def __init__(self, run_logger: Logger) -> None:
        self.run_logger = run_logger

    @property
    def name(self) -> str:
        return "write_calendar_entry"

    @property
    def description(self) -> str:
        return "Add an appointment to the calendar."

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "date": {
                    "type": "string",
                    "format": "date",
                    "description": "Date of the appointment, in YYYY-MM-DD format.",
                },
                "start_time": {
                    "type": "string",
                    "description": "Start time of the appointment, in HH:MM format (24h).",
                },
                "end_time": {
                    "type": "string",
                    "description": "End time of the appointment, in HH:MM format (24h).",
                },
                "title": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Title of the appointment.",
                },
            },
            "required": ["date", "start_time", "end_time", "title"],
            "additionalProperties": False,
        }

    def run(self, arguments_json: str, is_preview: bool) -> str:
        arguments = json.loads(arguments_json)

        date_string = arguments["date"]
        Utils.parse_date(date_string)
        start_time = arguments["start_time"]
        end_time = arguments["end_time"]
        if Utils.parse_time(end_time) <= Utils.parse_time(start_time):
            raise ValueError("End time must be after start time")
        title = arguments["title"].strip()
        if not title:
            raise ValueError("Title must not be empty")

        appointment = {
            "date": date_string,
            "start_time": start_time,
            "end_time": end_time,
            "title": title,
        }

        #ask the user if needed

        if is_preview:
            self.run_logger.log_event(Event.APPROVAL_REQUEST, tool=self.name, args=appointment)
            print(f"Should the following appointment be added to the calendar? [y\\N]\n"
                  f" {date_string} {start_time}-{end_time}: {title}")
            answer = input().strip().lower()

            #action denied

            if answer != "y":
                self.run_logger.log_event(
                    Event.APPROVAL_DENIED, tool=self.name, args={"answer": answer}
                )
                return json.dumps({"status": "not created", "reason": "User declined to create the appointment"})

            #action approved
            
            self.run_logger.log_event(
                Event.APPROVAL_GRANTED, tool=self.name, args={"answer": answer}
            )

        CALENDAR_FILE.parent.mkdir(parents=True, exist_ok=True)
        with CALENDAR_FILE.open("a", encoding="utf-8") as calendar_file:
            calendar_file.write(json.dumps(appointment, ensure_ascii=False) + "\n")

        print(f"An appointment was added to the calendar:\n"
            f" {date_string} {start_time}-{end_time}: {title}")

        return json.dumps({"status": "created", "appointment": appointment})
