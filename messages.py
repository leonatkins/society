from dataclasses import dataclass


@dataclass(frozen=True)
class AgentMessage:
    sender: str
    recipients: tuple[str, ...]
    content: str
    is_broadcast: bool = False
