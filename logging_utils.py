import logging
from copy import copy

from rich.markup import escape


class AgentFormatter(logging.Formatter):
    def __init__(
        self,
        colors: dict[str, str] | None,
        fmt: str,
        datefmt: str | None = None,
    ) -> None:
        super().__init__(fmt, datefmt)
        self.colors = colors

    def format(self, record: logging.LogRecord) -> str:
        formatted_record = copy(record)

        formatted_record.name = self.color_name(record.name)

        recipients = getattr(record, "recipients", ())

        if recipients:
            audience = ", ".join(self.color_name(name) for name in recipients)
            if getattr(record, "is_broadcast", False):
                audience = (
                    "Everyone" if self.colors is not None else f"Everyone ({audience})"
                )
            formatted_record.name += f" → {audience}"

        if self.colors is not None:
            formatted_record.msg = escape(record.getMessage())
            formatted_record.args = ()

        return super().format(formatted_record)

    def color_name(self, name: str) -> str:
        if self.colors is None:
            return name

        color = self.colors.get(name)

        if color is None:
            return escape(name)

        return f"[{color}]{escape(name)}[/{color}]"
