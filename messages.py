from dataclasses import dataclass


@dataclass(frozen=True)
class AgentMessage:
    sender: str
    recipient: str
    content: str
