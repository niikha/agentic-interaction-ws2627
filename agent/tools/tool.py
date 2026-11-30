from abc import ABC, abstractmethod
from typing import Any, Dict


class Tool(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @property
    @abstractmethod
    def description(self) -> str:
        raise NotImplementedError

    @property
    @abstractmethod
    def parameters(self) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def run(self, arguments_json: str, is_preview: bool) -> str:
        raise NotImplementedError
