from dataclasses import dataclass
from typing import Callable

READ, WRITE, SEND_DELETE = "READ", "WRITE", "SEND_DELETE"


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    parameters: dict  # JSON schema
    risk: str
    func: Callable

    def spec(self) -> dict:
        return {"type": "function",
                "function": {"name": self.name,
                             "description": self.description,
                             "parameters": self.parameters}}
