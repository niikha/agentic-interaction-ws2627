from typing import Any, Dict

from .tool import Tool
from ..utils import Utils


class NotesList(Tool):
    @property
    def name(self) -> str:
        return "noteslist"

    @property
    def description(self) -> str:
        return (
            "Retrieve the list of available notes, with the id, date, title, "
            "and path of each note. Does not include the notes' contents; "
            "use readnote to retrieve them."
        )

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        }

    def run(self, arguments_json: str, is_preview: bool) -> str:
        return Utils.fetch_data_from_base_url(
            "notes/index.json",
            "No notes available",
        )
