from time import perf_counter
from typing import Any, Dict, List

from ..logger import Event, Logger
from ..utils import Utils
from .noteslist import NotesList
from .readcalendar import ReadCalendar
from .readnote import ReadNote
from .tool import Tool
from .transit import Transit
from .weather import Weather
from .weather2 import Weather2
from .writecalendar import WriteCalendar


class ToolProvider:
    def __init__(self, run_logger: Logger, condition: str) -> None:
        self.run_logger = run_logger
        self.is_preview = condition != "direct"
        self.tools: List[Tool] = [
            ReadCalendar(),
            WriteCalendar(run_logger),
            Weather(),
            #Weather2(),
            Transit(),
            NotesList(),
            ReadNote(),
            ]

    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": registered_tool.name,
                    "description": registered_tool.description,
                    "parameters": registered_tool.parameters,
                },
            }
            for registered_tool in self.tools
        ]

    def run_tool(self, name: str, arguments_json: str) -> str:
        self.run_logger.log_event(
            Event.TOOL_CALL,
            tool=name,
            args=arguments_json,
        )
        started_at = perf_counter()
        result_args = None
        succeeded = False

        try:
            registered_tool = next(
                (item for item in self.tools if item.name == name),
                None,
            )
            if registered_tool is None:
                raise ValueError(f"Unsupported tool: {name}")

            result = registered_tool.run(arguments_json, self.is_preview)
            result_args = {"result": result}
            succeeded = True
            return result

        except Exception as error:
            result_args = Utils.error_to_args(error)
            return f"An error occurred while running tool '{name}': {error}"

        finally:
            self.run_logger.log_event(
                Event.TOOL_RESULT,
                tool=name,
                args=result_args,
                ok=succeeded,
                duration_ms=(perf_counter() - started_at) * 1000,
            )
