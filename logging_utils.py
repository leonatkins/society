import logging
from copy import copy

from rich.markup import escape

AGENT_COLORS = {
    "Jupiter": "cyan",
    "Saturn": "yellow",
    "Neptune": "blue",
    "Mars": "red",
}


class AgentFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        colored_record = copy(record)

        name = record.name
        color = AGENT_COLORS.get(name)

        if color is not None:
            colored_record.name = f"[{color}]{name}[/{color}]"

        colored_record.msg = escape(colored_record.getMessage())
        colored_record.args = ()

        return super().format(colored_record)
