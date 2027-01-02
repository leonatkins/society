import asyncio
import unittest
from dataclasses import FrozenInstanceError
from unittest.mock import AsyncMock, patch

from agent import Agent
from messages import AgentMessage
from society import Society
from tools import execute_tool, tool_registry


class TestSociety(unittest.TestCase):
    def test_agent_registration(self) -> None:
        society = Society()
        agent = Agent("Jupiter")

        society.register_agent(agent, "cyan")

        self.assertIs(society.agents["Jupiter"], agent)
        self.assertEqual(society.agent_colors["Jupiter"], "cyan")

    def test_duplicate_registration(self) -> None:
        society = Society()
        original = Agent("Jupiter")
        society.register_agent(original, "cyan")

        with self.assertRaises(ValueError):
            society.register_agent(Agent("Jupiter"), "red")

        self.assertIs(society.agents["Jupiter"], original)
        self.assertEqual(society.agent_colors["Jupiter"], "cyan")

    def test_agent_discovery(self) -> None:
        society = Society()
        self.assertEqual(society.get_agent_names(), [])

        society.register_agent(Agent("Jupiter"), "cyan")
        society.register_agent(Agent("Saturn"), "yellow")
        society.register_agent(Agent("Mars"), "red")
        society.register_agent(Agent("Neptune"), "green")

        self.assertCountEqual(
            society.get_agent_names(), ["Jupiter", "Saturn", "Mars", "Neptune"]
        )


class TestMessageDelivery(unittest.TestCase):
    def setUp(self) -> None:
        self.society = Society()
        self.jupiter = Agent("Jupiter")
        self.saturn = Agent("Saturn")
        self.mars = Agent("Mars")
        self.society.register_agent(self.jupiter, "cyan")
        self.society.register_agent(self.saturn, "yellow")
        self.society.register_agent(self.mars, "red")

    def test_message_delivery(self) -> None:
        self.society.send_message("Jupiter", ["Saturn"], "Hello!")

        self.assertEqual(
            self.saturn.inbox.get_nowait(),
            AgentMessage(sender="Jupiter", recipients=("Saturn",), content="Hello!"),
        )
        self.assertTrue(self.saturn.inbox.empty())

    def test_inbox_isolation(self) -> None:
        original_messages = self.saturn.messages.copy()

        self.society.send_message("Jupiter", ["Saturn"], "Hello!")

        self.assertTrue(self.jupiter.inbox.empty())
        self.assertTrue(self.mars.inbox.empty())
        self.assertEqual(self.saturn.inbox.qsize(), 1)
        self.assertEqual(self.saturn.messages, original_messages)

    def test_fifo_delivery(self) -> None:
        self.society.send_message("Jupiter", ["Saturn"], "First")
        self.society.send_message("Mars", ["Saturn"], "Second")
        self.society.send_message("Jupiter", ["Saturn"], "Third")

        received = [self.saturn.inbox.get_nowait() for _ in range(3)]

        self.assertEqual(
            received,
            [
                AgentMessage("Jupiter", ("Saturn",), "First"),
                AgentMessage("Mars", ("Saturn",), "Second"),
                AgentMessage("Jupiter", ("Saturn",), "Third"),
            ],
        )
        self.assertTrue(self.saturn.inbox.empty())

    def test_unknown_agent_rejected(self) -> None:
        for sender, recipient in [("Unknown", "Saturn"), ("Jupiter", "Unknown")]:
            with self.subTest(sender=sender, recipient=recipient):
                with self.assertRaises(ValueError):
                    self.society.send_message(sender, [recipient], "Hello!")

        self.assertTrue(
            all(agent.inbox.empty() for agent in self.society.agents.values())
        )

    def test_empty_content_rejected(self) -> None:
        for content in ("", " ", "\t\n"):
            with self.subTest(content=content):
                with self.assertRaises(ValueError):
                    self.society.send_message("Jupiter", ["Saturn"], content)

        self.assertTrue(self.saturn.inbox.empty())

    def test_message_is_immutable(self) -> None:
        self.society.send_message("Jupiter", ["Saturn"], "Hello!")
        message = self.saturn.inbox.get_nowait()

        with self.assertRaises(FrozenInstanceError):
            setattr(message, "sender", "Mars")

    def test_group_message_preserves_audience(self) -> None:
        with self.assertLogs(self.jupiter.logger, level="INFO") as captured:
            result = execute_tool(
                "send_message",
                '{"recipients": ["Mars", "Saturn"], "content": "Meet at noon!"}',
                self.jupiter.tool_registry,
            )

        expected = AgentMessage("Jupiter", ("Mars", "Saturn"), "Meet at noon!")
        self.assertEqual(result.content, "Message delivered to Mars, Saturn")
        self.assertEqual(self.mars.inbox.get_nowait(), expected)
        self.assertEqual(self.saturn.inbox.get_nowait(), expected)
        self.assertTrue(self.jupiter.inbox.empty())
        self.assertEqual(len(captured.records), 1)
        self.assertEqual(getattr(captured.records[0], "recipients", None), expected.recipients)

    def test_group_delivery_is_atomic(self) -> None:
        cases = [
            (["Saturn", "Unknown"], "Invalid sender or recipient"),
            (["Saturn", "Saturn"], "Duplicate recipients"),
            (["Saturn", "Jupiter"], "Cannot send a message to yourself"),
            ([], "At least one recipient"),
        ]
        for recipients, error in cases:
            with self.subTest(recipients=recipients):
                with self.assertRaisesRegex(ValueError, error):
                    self.society.send_message("Jupiter", recipients, "Hello!")
                self.assertTrue(all(agent.inbox.empty() for agent in self.society.agents.values()))

    def test_broadcast_delivery_and_logging(self) -> None:
        with self.assertLogs(self.jupiter.logger, level="INFO") as captured:
            result = execute_tool("broadcast_message", '{"content": "Hello, everyone!"}', self.jupiter.tool_registry)

        expected = AgentMessage("Jupiter", ("Saturn", "Mars"), "Hello, everyone!", True)
        self.assertEqual(result.content, "Message broadcast to Saturn, Mars")
        self.assertEqual(self.saturn.inbox.get_nowait(), expected)
        self.assertEqual(self.mars.inbox.get_nowait(), expected)
        self.assertTrue(self.jupiter.inbox.empty())
        self.assertEqual(len(captured.records), 1)
        self.assertTrue(getattr(captured.records[0], "is_broadcast", False))

    def test_broadcast_rejects_invalid_content_and_sender_override(self) -> None:
        for arguments, error in [
            ('{"content": " "}', "Message failed"),
            ('{"content": null}', "Message failed"),
            ('{"sender": "Mars", "content": "Hello!"}', "TypeError"),
        ]:
            with self.subTest(arguments=arguments):
                result = execute_tool("broadcast_message", arguments, self.jupiter.tool_registry)
                self.assertIn(error, result.content)
                self.assertTrue(all(agent.inbox.empty() for agent in self.society.agents.values()))

    def test_broadcast_requires_other_agents(self) -> None:
        society = Society()
        jupiter = Agent("Jupiter")
        society.register_agent(jupiter, "cyan")

        result = execute_tool("broadcast_message", '{"content": "Hello!"}', jupiter.tool_registry)

        self.assertIn("At least one recipient", result.content)
        self.assertTrue(jupiter.inbox.empty())


class TestMessagingTool(unittest.TestCase):
    def setUp(self) -> None:
        self.society = Society()
        self.jupiter = Agent("Jupiter")
        self.saturn = Agent("Saturn")
        self.society.register_agent(self.jupiter, "cyan")
        self.society.register_agent(self.saturn, "yellow")

    def test_registered_schema(self) -> None:
        for agent in (self.jupiter, self.saturn):
            with self.subTest(agent=agent.name):
                schemas = [
                    schema["function"]
                    for schema in agent.tool_schemas
                    if schema["type"] == "function"
                    and schema["function"]["name"] == "send_message"
                ]
                self.assertEqual(len(schemas), 1)
                self.assertEqual(
                    schemas[0].get("parameters"),
                    {
                        "type": "object",
                        "properties": {
                            "recipients": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Names of the receiving agents",
                            },
                            "content": {
                                "type": "string",
                                "description": "Content of the message",
                            },
                        },
                        "required": ["recipients", "content"],
                        "additionalProperties": False,
                    },
                )

        self.assertNotIn("send_message", tool_registry)
        self.assertNotIn("broadcast_message", tool_registry)
        self.assertIsNot(
            self.jupiter.tool_registry["send_message"],
            self.saturn.tool_registry["send_message"],
        )

    def test_broadcast_schema_has_only_content(self) -> None:
        for agent in (self.jupiter, self.saturn):
            schema = next(
                schema["function"] for schema in agent.tool_schemas
                if schema["type"] == "function" and schema["function"]["name"] == "broadcast_message"
            )
            self.assertEqual(schema.get("parameters"), {
                "type": "object",
                "properties": {"content": {"type": "string", "description": "Content of the message"}},
                "required": ["content"],
                "additionalProperties": False,
            })
        self.assertIsNot(self.jupiter.tool_registry["broadcast_message"], self.saturn.tool_registry["broadcast_message"])

    def test_bound_sender_identity(self) -> None:
        for sender, recipient in (
            (self.jupiter, self.saturn),
            (self.saturn, self.jupiter),
        ):
            with self.subTest(sender=sender.name):
                result = execute_tool(
                    "send_message",
                    f'{{"recipients": ["{recipient.name}"], "content": "Hello!"}}',
                    sender.tool_registry,
                )

                self.assertEqual(result.content, f"Message delivered to {recipient.name}")
                self.assertIsNone(result.wait_duration)
                self.assertEqual(
                    recipient.inbox.get_nowait(),
                    AgentMessage(sender.name, (recipient.name,), "Hello!"),
                )
                self.assertTrue(sender.inbox.empty())

    def test_sender_override_rejected(self) -> None:
        result = execute_tool(
            "send_message",
            '{"sender": "Saturn", "recipients": ["Saturn"], "content": "Hello!"}',
            self.jupiter.tool_registry,
        )

        self.assertIn("TypeError", result.content)
        self.assertTrue(self.jupiter.inbox.empty())
        self.assertTrue(self.saturn.inbox.empty())

    def test_invalid_tool_arguments(self) -> None:
        cases = [
            ('{"recipients": ["Unknown"], "content": "Hello!"}', "Invalid sender or recipient"),
            ('{"recipients": ["Saturn"], "content": " "}', "Content cannot be empty"),
            ('{"recipients": 10, "content": "Hello!"}', "Recipients must be a list of strings"),
            ('{"recipients": "Saturn", "content": "Hello!"}', "Recipients must be a list of strings"),
            ('{"recipients": ["Saturn", 10], "content": "Hello!"}', "Recipients must be a list of strings"),
            ('{"recipients": ["Saturn"], "content": true}', "content must be a string"),
        ]

        for arguments, expected in cases:
            with self.subTest(arguments=arguments):
                result = execute_tool("send_message", arguments, self.jupiter.tool_registry)
                self.assertIn("Message failed", result.content)
                self.assertIn(expected, result.content)
                self.assertIsNone(result.wait_duration)
                self.assertTrue(self.jupiter.inbox.empty())
                self.assertTrue(self.saturn.inbox.empty())

    def test_delivery_log(self) -> None:
        with self.assertLogs(self.jupiter.logger, level="INFO") as captured:
            self.society.send_message("Jupiter", ["Saturn"], "Hello!")

        self.assertEqual(len(captured.records), 1)
        record = captured.records[0]
        self.assertEqual(record.name, "Jupiter")
        self.assertEqual(getattr(record, "recipients", None), ("Saturn",))
        self.assertEqual(record.getMessage(), "Hello!")

    def test_failed_delivery_not_logged(self) -> None:
        with self.assertNoLogs(self.jupiter.logger, level="INFO"):
            result = execute_tool(
                "send_message",
                '{"recipients": ["Unknown"], "content": "Hello!"}',
                self.jupiter.tool_registry,
            )

        self.assertIn("Message failed", result.content)


class TestSocietyExecution(unittest.IsolatedAsyncioTestCase):
    async def test_group_and_broadcast_wake_only_recipients(self) -> None:
        society = Society()
        agents = {name: Agent(name) for name in ("Jupiter", "Saturn", "Mars", "Neptune")}
        for agent in agents.values():
            society.register_agent(agent, "cyan")

        waiting = {name: asyncio.create_task(agents[name].wait_for_message(60)) for name in ("Saturn", "Mars", "Neptune")}
        try:
            await asyncio.sleep(0)
            society.send_message("Jupiter", ["Saturn", "Mars"], "Group message")
            await asyncio.wait_for(asyncio.gather(waiting["Saturn"], waiting["Mars"]), timeout=1)
            self.assertFalse(waiting["Neptune"].done())
            self.assertTrue(agents["Neptune"].inbox.empty())

            society.broadcast_message("Jupiter", "Broadcast")
            await asyncio.wait_for(waiting["Neptune"], timeout=1)
            self.assertEqual(agents["Saturn"].inbox.qsize(), 1)
            self.assertEqual(agents["Mars"].inbox.qsize(), 1)
        finally:
            for task in waiting.values():
                task.cancel()
            await asyncio.gather(*waiting.values(), return_exceptions=True)

    async def test_agents_receive_roster_before_execution(self) -> None:
        society = Society()
        jupiter = Agent("Jupiter")
        saturn = Agent("Saturn")
        society.register_agent(jupiter, "cyan")
        society.register_agent(saturn, "yellow")

        async def verify_roster() -> None:
            self.assertEqual(jupiter.known_agents, ["Saturn"])
            self.assertEqual(saturn.known_agents, ["Jupiter"])

        with (
            patch.object(jupiter, "run", AsyncMock(side_effect=verify_roster)),
            patch.object(saturn, "run", AsyncMock(side_effect=verify_roster)),
        ):
            await society.run()

    async def test_concurrent_execution(self) -> None:
        society = Society()
        jupiter = Agent("Jupiter")
        saturn = Agent("Saturn")
        society.register_agent(jupiter, "cyan")
        society.register_agent(saturn, "yellow")

        jupiter_started = asyncio.Event()
        saturn_started = asyncio.Event()

        async def run_jupiter() -> None:
            jupiter_started.set()
            await saturn_started.wait()

        async def run_saturn() -> None:
            saturn_started.set()
            await jupiter_started.wait()

        mock_jupiter = AsyncMock(side_effect=run_jupiter)
        mock_saturn = AsyncMock(side_effect=run_saturn)

        with (
            patch.object(jupiter, "run", mock_jupiter),
            patch.object(saturn, "run", mock_saturn),
        ):
            await asyncio.wait_for(society.run(), timeout=2)

        mock_jupiter.assert_awaited_once_with()
        mock_saturn.assert_awaited_once_with()
