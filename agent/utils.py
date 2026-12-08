import json
import os
from datetime import date, time
from typing import Any
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import urlopen

from dotenv import load_dotenv

load_dotenv()

DATA_BASE_URL = os.environ["DATA_BASE_URL"]


class Utils:
    @staticmethod
    def normalize_city_name(value: str) -> str:
        normalized = value.lower().translate(
            str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue"})
        )
        return quote(normalized, safe="")

    @staticmethod
    def parse_date(value: str) -> date:
        parsed_date = date.fromisoformat(value)
        if parsed_date.isoformat() != value:
            raise ValueError(f"Date must use YYYY-MM-DD format: {value}")
        return parsed_date

    @staticmethod
    def parse_time(value: str) -> time:
        parsed_time = time.fromisoformat(value)
        if parsed_time.strftime("%H:%M") != value:
            raise ValueError(f"Time must use HH:MM format: {value}")
        return parsed_time

    @staticmethod
    def build_data_url(path: str) -> str:
        return f"{DATA_BASE_URL.rstrip('/')}/{path.lstrip('/')}"

    @staticmethod
    def fetch_json_from_base_url(path: str) -> Any:
        """Fetch and parse a JSON file. Unlike fetch_data_from_base_url, a 404 raises."""
        with urlopen(Utils.build_data_url(path)) as response:
            return json.loads(response.read().decode("utf-8"))

    @staticmethod
    def fetch_data_from_base_url(path: str, not_found_message: str) -> str:
        url = Utils.build_data_url(path)

        try:
            with urlopen(url) as response:
                result = response.read().decode("utf-8")
        except HTTPError as error:
            if error.code != 404:
                raise
            result = not_found_message
        return json.dumps(result)
