import json
from typing import Any, Dict
from urllib.parse import quote

from .tool import Tool
from ..utils import Utils


class ReadNote(Tool):
    @property
    def name(self) -> str:
        return "readnote"

    @property
    def description(self) -> str:
        return "Retrieve the full contents of one note by its id."

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Id of the note, as returned by noteslist.",
                },
            },
            "required": ["id"],
            "additionalProperties": False,
        }

    def run(self, arguments_json: str, is_preview: bool) -> str:
        arguments = json.loads(arguments_json)
        note_id = arguments["id"].strip()
        if not note_id:
            raise ValueError("Note id must not be empty")

        return Utils.fetch_data_from_base_url(
            f"notes/{quote(note_id, safe='')}.md",
            f"No note found with id {note_id}",
        )
