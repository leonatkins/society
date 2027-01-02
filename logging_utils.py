import logging
from copy import copy

from rich.markup import escape


class AgentFormatter(logging.Formatter):
    def __init__(self, colors: dict[str, str], fmt: str) -> None:
        super().__init__(fmt)
        self.colors = colors

    def format(self, record: logging.LogRecord) -> str:
        colored_record = copy(record)

        name = record.name
        color = self.colors.get(name)

        if color is not None:
            colored_record.name = f"[{color}]{name}[/{color}]"

        colored_record.msg = escape(colored_record.getMessage())
        colored_record.args = ()

        return super().format(colored_record)
