import logging
import unittest

from rich.text import Text

from logging_utils import AgentFormatter


class TestAgentFormatter(unittest.TestCase):
    def make_record(self, name: str, msg: str, args: tuple = ()) -> logging.LogRecord:
        return logging.LogRecord(
            name=name,
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg=msg,
            args=args,
            exc_info=None,
        )

    def make_formatter(self) -> AgentFormatter:
        return AgentFormatter({"Jupiter": "cyan"}, "%(name)s: %(message)s")

    def test_agent_color(self) -> None:
        record = self.make_record("Jupiter", "Hello!")
        formatter = self.make_formatter()

        self.assertEqual(formatter.format(record), "[cyan]Jupiter[/cyan]: Hello!")

    def test_unknown_logger(self) -> None:
        record = self.make_record("Leon", "test")
        formatter = self.make_formatter()

        self.assertEqual(formatter.format(record), "Leon: test")

    def test_message_escaping(self) -> None:
        record = self.make_record("Jupiter", "[green]Hello[/green]")
        formatter = self.make_formatter()

        self.assertEqual(
            Text.from_markup(formatter.format(record)).plain,
            "Jupiter: [green]Hello[/green]",
        )

    def test_record_preservation(self) -> None:
        record = self.make_record("Jupiter", "Testing for %s seconds", (10,))
        formatter = self.make_formatter()

        formatter.format(record)

        self.assertEqual(record.name, "Jupiter")
        self.assertEqual(record.msg, "Testing for %s seconds")
        self.assertEqual(record.args, (10,))
