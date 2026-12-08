import os
from datetime import date, time
from typing import Any, Optional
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

    # Log arguments describing an exception.
    @staticmethod
    def error_to_args(error: Exception) -> dict[str, Any]:
        return {
            "exception_type": type(error).__name__,
            "exception": str(error),
        }

    # Return the response body as text. On a 404, return not_found_message if
    # it is given; otherwise the error is raised.
    @staticmethod
    def fetch_data_from_base_url(
        path: str, not_found_message: Optional[str] = None
    ) -> str:
        url = f"{DATA_BASE_URL.rstrip('/')}/{path.lstrip('/')}"
        try:
            with urlopen(url) as response:
                return response.read().decode("utf-8")
        except HTTPError as error:
            if error.code != 404 or not_found_message is None:
                raise
            return not_found_message
