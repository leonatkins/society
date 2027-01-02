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

    def test_recipient_color(self) -> None:
        record = self.make_record("Jupiter", "%s", ("Hello!",))
        record.__dict__["recipients"] = ("Saturn",)
        formatter = AgentFormatter(
            {"Jupiter": "cyan", "Saturn": "yellow"}, "%(name)s: %(message)s"
        )

        self.assertEqual(
            formatter.format(record),
            "[cyan]Jupiter[/cyan] → [yellow]Saturn[/yellow]: Hello!",
        )

    def test_plain_message(self) -> None:
        record = self.make_record("Jupiter", "Waiting for %s seconds", (10,))
        formatter = AgentFormatter(None, "%(name)s: %(message)s")

        self.assertEqual(formatter.format(record), "Jupiter: Waiting for 10 seconds")

    def test_group_recipient_colors(self) -> None:
        record = self.make_record("Jupiter", "%s", ("Hello!",))
        record.__dict__["recipients"] = ("Saturn", "Mars")
        formatter = AgentFormatter(
            {"Jupiter": "cyan", "Saturn": "yellow", "Mars": "red"},
            "%(name)s: %(message)s",
        )

        self.assertEqual(
            formatter.format(record),
            "[cyan]Jupiter[/cyan] → [yellow]Saturn[/yellow], [red]Mars[/red]: Hello!",
        )
        self.assertEqual(getattr(record, "recipients", None), ("Saturn", "Mars"))
        self.assertEqual(record.name, "Jupiter")

    def test_broadcast_formats(self) -> None:
        record = self.make_record("Jupiter", "%s", ("Hello!",))
        record.__dict__["recipients"] = ("Saturn", "Mars")
        record.__dict__["is_broadcast"] = True
        terminal_formatter = self.make_formatter()
        file_formatter = AgentFormatter(None, "%(name)s: %(message)s")

        self.assertEqual(terminal_formatter.format(record), "[cyan]Jupiter[/cyan] → Everyone: Hello!")
        self.assertEqual(file_formatter.format(record), "Jupiter → Everyone (Saturn, Mars): Hello!")

    def test_plain_agent_message(self) -> None:
        record = self.make_record("Jupiter", "%s", ("[green]Hello[/green]",))
        record.__dict__["recipients"] = ("Saturn",)
        formatter = AgentFormatter(None, "%(name)s: %(message)s")

        self.assertEqual(
            formatter.format(record), "Jupiter → Saturn: [green]Hello[/green]"
        )

    def test_file_timestamp(self) -> None:
        record = self.make_record("Jupiter", "Hello!")
        formatter = AgentFormatter(
            None,
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%H:%M:%S",
        )

        expected_time = formatter.formatTime(record, "%H:%M:%S")
        self.assertEqual(
            formatter.format(record), f"{expected_time} [INFO] Jupiter: Hello!"
        )
