import asyncio
import unittest
from json import loads
from unittest.mock import AsyncMock, patch

import httpx2
from openai import APITimeoutError
from openai.types.chat import (
    ChatCompletionFunctionToolParam,
    ChatCompletionMessageParam,
    ChatCompletionToolParam,
)

from agent import (
    GLOBAL_SYSTEM_PROMPT,
    Agent,
    InferenceSessionResult,
    SessionOutcome,
)
from inference import InferenceResult
from messages import AgentMessage
from tools import ToolFunction, tool_registry, tools


def message_text(message: ChatCompletionMessageParam) -> str:
    content = message.get("content")
    if not isinstance(content, str):
        raise AssertionError("Expected a message with text content")
    return content


class TestAgentKnowledge(unittest.TestCase):
    def test_known_agents_excludes_self(self) -> None:
        agent = Agent("Jupiter")
        agent.set_known_agents(["Jupiter", "Saturn", "Mars", "Neptune"])

        self.assertEqual(agent.known_agents, ["Saturn", "Mars", "Neptune"])
        self.assertEqual(agent.messages[0]["role"], "system")
        content = message_text(agent.messages[0])
        self.assertIn(GLOBAL_SYSTEM_PROMPT.strip(), content)
        self.assertIn("Your name is Jupiter.", content)
        self.assertIn("Other agents: Saturn, Mars, Neptune", content)

    def test_known_agents_replaces_previous_roster(self) -> None:
        agent = Agent("Jupiter")
        agent.add_user_message("Hello!")
        original_user_message = agent.messages[1]

        agent.set_known_agents(["Jupiter", "Saturn"])
        agent.set_known_agents(["Jupiter", "Mars"])

        self.assertEqual(agent.known_agents, ["Mars"])
        content = message_text(agent.messages[0])
        self.assertIn("Other agents: Mars", content)
        self.assertNotIn("Saturn", content)
        self.assertEqual(len(agent.messages), 2)
        self.assertIs(agent.messages[1], original_user_message)

    def test_known_agents_empty_roster(self) -> None:
        agent = Agent("Jupiter")
        agent.set_known_agents(["Jupiter"])

        self.assertEqual(agent.known_agents, [])
        self.assertIn("Other agents: None", message_text(agent.messages[0]))


class TestAgentInbox(unittest.TestCase):
    def test_agent_message_translation(self) -> None:
        agent = Agent("Saturn")
        message = AgentMessage("Jupiter", ("Saturn",), 'Hello, "Saturn"!\n你好')

        agent.add_agent_message(message)

        chat_message = agent.messages[-1]
        self.assertEqual(chat_message["role"], "user")
        self.assertEqual(
            loads(message_text(chat_message)),
            {
                "event": "agent_message",
                "sender": "Jupiter",
                "recipients": ["Saturn"],
                "is_broadcast": False,
                "content": message.content,
            },
        )

    def test_process_inbox_in_arrival_order(self) -> None:
        agent = Agent("Saturn")
        agent.add_user_message("The simulation has started")
        original_messages = agent.messages.copy()
        agent.inbox.put_nowait(AgentMessage("Jupiter", ("Saturn",), "First"))
        agent.inbox.put_nowait(AgentMessage("Mars", ("Saturn",), "Second"))

        agent.process_inbox()

        self.assertEqual(agent.messages[:2], original_messages)
        self.assertEqual(len(agent.messages), 4)
        self.assertEqual(
            [loads(message_text(message)) for message in agent.messages[2:]],
            [
                {
                    "event": "agent_message",
                    "sender": "Jupiter",
                    "recipients": ["Saturn"],
                    "is_broadcast": False,
                    "content": "First",
                },
                {
                    "event": "agent_message",
                    "sender": "Mars",
                    "recipients": ["Saturn"],
                    "is_broadcast": False,
                    "content": "Second",
                },
            ],
        )
        self.assertTrue(agent.inbox.empty())

        agent.process_inbox()

        self.assertEqual(len(agent.messages), 4)

    def test_empty_inbox_preserves_history(self) -> None:
        agent = Agent("Saturn")
        original_messages = agent.messages.copy()

        agent.process_inbox()

        self.assertEqual(agent.messages, original_messages)


class TestAgentTools(unittest.TestCase):
    def make_schema(self, name: str) -> ChatCompletionFunctionToolParam:
        return {"type": "function", "function": {"name": name}}

    def sample_tool(self) -> str:
        return "Sample result"

    def test_default_tools_are_copied(self) -> None:
        agent = Agent("Jupiter")

        self.assertEqual(agent.tool_registry, tool_registry)
        self.assertEqual(agent.tool_schemas, tools)
        self.assertIsNot(agent.tool_registry, tool_registry)
        self.assertIsNot(agent.tool_schemas, tools)

    def test_custom_tool_registration_isolated(self) -> None:
        jupiter = Agent("Jupiter")
        saturn = Agent("Saturn")
        schema = self.make_schema("sample_tool")
        function = self.sample_tool

        jupiter.register_tool(schema, function)

        self.assertIs(jupiter.tool_registry["sample_tool"], function)
        self.assertIn(schema, jupiter.tool_schemas)
        self.assertNotIn("sample_tool", saturn.tool_registry)
        self.assertNotIn(schema, saturn.tool_schemas)
        self.assertNotIn("sample_tool", tool_registry)
        self.assertNotIn(schema, tools)

    def test_duplicate_custom_tool_rejected(self) -> None:
        agent = Agent("Jupiter")
        schema = self.make_schema("sample_tool")
        function = self.sample_tool
        agent.register_tool(schema, function)

        with self.assertRaises(ValueError):
            agent.register_tool(schema, lambda: "Replacement")

        self.assertIs(agent.tool_registry["sample_tool"], function)
        self.assertEqual(agent.tool_schemas.count(schema), 1)

    def test_duplicate_default_tool_rejected(self) -> None:
        agent = Agent("Jupiter")
        original_wait = agent.tool_registry["wait"]
        original_schemas = agent.tool_schemas.copy()

        with self.assertRaises(ValueError):
            agent.register_tool(self.make_schema("wait"), self.sample_tool)

        self.assertIs(agent.tool_registry["wait"], original_wait)
        self.assertEqual(agent.tool_schemas, original_schemas)


class TestAgent(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.enterContext(patch("agent.MIN_INFERENCE_INTERVAL", 0.0))

    async def test_inbox_processed_before_inference(self) -> None:
        agent = Agent("Saturn")
        agent.inbox.put_nowait(AgentMessage("Jupiter", ("Saturn",), "Hello!"))

        async def simulate_inference(
            messages: list[ChatCompletionMessageParam],
            registry: dict[str, ToolFunction],
            schemas: list[ChatCompletionToolParam],
        ) -> InferenceResult:
            self.assertIs(registry, agent.tool_registry)
            self.assertIs(schemas, agent.tool_schemas)
            self.assertEqual(
                loads(message_text(messages[-1])),
                {
                    "event": "agent_message",
                    "sender": "Jupiter",
                    "recipients": ["Saturn"],
                    "is_broadcast": False,
                    "content": "Hello!",
                },
            )
            self.assertTrue(agent.inbox.empty())
            return InferenceResult(
                content="Hello, Jupiter!",
                elapsed=1.0,
                prompt_tokens=10,
                completion_tokens=10,
                total_tokens=20,
                has_tool_calls=False,
            )

        with patch(
            "agent.generate_response",
            AsyncMock(side_effect=simulate_inference),
        ):
            session_result = await agent.run_inference_session()

        self.assertEqual(session_result.outcome, SessionOutcome.COMPLETED)
        await asyncio.wait_for(agent.inbox.join(), timeout=1)

    async def test_recovery(self) -> None:
        agent = Agent("Jupiter")

        continuing_result = InferenceResult(
            content=None,
            elapsed=0.1,
            prompt_tokens=100,
            completion_tokens=20,
            total_tokens=120,
            has_tool_calls=True,
        )

        final_result = InferenceResult(
            content="FINAL RESULT",
            elapsed=0.1,
            prompt_tokens=100,
            completion_tokens=20,
            total_tokens=120,
            has_tool_calls=False,
        )

        timeout_error = APITimeoutError(
            request=httpx2.Request(
                "POST", "http://localhost:1234/v1/chat/completions"
            )
        )

        mock_inference = AsyncMock(
            side_effect=[
                timeout_error,
                timeout_error,
                continuing_result,
                timeout_error,
                final_result,
            ]
        )

        with (
            patch("agent.generate_response", mock_inference),
            patch("agent.MAX_CONSECUTIVE_FAILURES", 3),
            patch("agent.INFERENCE_RECOVERY_DELAY", 0),
            patch("agent.MAX_INFERENCE_CALLS", 10),
        ):
            session_result = await agent.run_inference_session()

        self.assertEqual(session_result.outcome, SessionOutcome.COMPLETED)
        self.assertEqual(mock_inference.await_count, 5)

    async def test_inference_limit(self) -> None:

        agent = Agent("Saturn")

        inference_with_tools = InferenceResult(
            content=None,
            elapsed=1.0,
            prompt_tokens=100,
            completion_tokens=100,
            total_tokens=200,
            has_tool_calls=True,
        )

        use_tools = AsyncMock(side_effect=[inference_with_tools] * 4)

        with (
            patch("agent.MAX_INFERENCE_CALLS", 3),
            patch("agent.generate_response", use_tools),
        ):
            session_result = await agent.run_inference_session()

        self.assertEqual(session_result.outcome, SessionOutcome.LIMIT)
        self.assertEqual(use_tools.await_count, 3)

    async def test_unexpected_exception(self) -> None:
        agent = Agent("Mars")

        mock_inference = AsyncMock(
            side_effect=ValueError("Unexpected programming error")
        )

        with (
            patch("agent.generate_response", mock_inference),
            self.assertRaises(ValueError),
        ):
            await agent.run_inference_session()

        self.assertEqual(mock_inference.await_count, 1)

    async def test_concurrent_recovery(self) -> None:
        jupiter = Agent("Jupiter")
        jupiter_failed = False

        saturn = Agent("Saturn")

        final_result = InferenceResult(
            content="Final",
            elapsed=1.0,
            prompt_tokens=100,
            completion_tokens=100,
            total_tokens=200,
            has_tool_calls=False,
        )

        timeout_error = APITimeoutError(
            request=httpx2.Request(
                "POST", "http://localhost:1010/v1/chat/completions"
            )
        )

        execution_order: list[str] = []

        def simulate_inference(
            messages: list[ChatCompletionMessageParam],
            registry: dict[str, ToolFunction],
            schemas: list[ChatCompletionToolParam],
        ) -> InferenceResult:
            nonlocal jupiter_failed

            if messages is jupiter.messages:
                self.assertIs(registry, jupiter.tool_registry)
                self.assertIs(schemas, jupiter.tool_schemas)
                if not jupiter_failed:
                    jupiter_failed = True
                    execution_order.append("Jupiter failed")
                    raise timeout_error

                execution_order.append("Jupiter recovered")

            elif messages is saturn.messages:
                self.assertIs(registry, saturn.tool_registry)
                self.assertIs(schemas, saturn.tool_schemas)
                execution_order.append("Saturn succeeded")

            return final_result

        mock_inference = AsyncMock(side_effect=simulate_inference)

        with (
            patch("agent.generate_response", mock_inference),
            patch("agent.MAX_CONSECUTIVE_FAILURES", 3),
            patch("agent.INFERENCE_RECOVERY_DELAY", 0.01),
        ):
            (
                jupiter_session_result,
                saturn_session_result,
            ) = await asyncio.gather(
                jupiter.run_inference_session(),
                saturn.run_inference_session(),
            )

        self.assertEqual(
            execution_order,
            [
                "Jupiter failed",
                "Saturn succeeded",
                "Jupiter recovered",
            ],
        )

        self.assertEqual(
            jupiter_session_result.outcome, SessionOutcome.COMPLETED
        )
        self.assertEqual(
            saturn_session_result.outcome, SessionOutcome.COMPLETED
        )
        self.assertEqual(mock_inference.await_count, 3)

    async def test_cancellation(self) -> None:
        agent = Agent("Neptune")
        inference_started = asyncio.Event()

        async def simulate_inference(
            messages: list[ChatCompletionMessageParam],
            registry: dict[str, ToolFunction],
            schemas: list[ChatCompletionToolParam],
        ) -> InferenceResult:
            inference_started.set()
            await asyncio.sleep(10)
            raise AssertionError("Inference should have been cancelled")

        mock_inference = AsyncMock(side_effect=simulate_inference)

        with patch("agent.generate_response", mock_inference):
            inference_loop = asyncio.create_task(agent.run_inference_session())
            await asyncio.wait_for(inference_started.wait(), timeout=2)
            inference_loop.cancel()

            with self.assertRaises(asyncio.CancelledError):
                await inference_loop

        self.assertTrue(inference_loop.cancelled())
        self.assertEqual(mock_inference.await_count, 1)

    async def test_inference_budget(self) -> None:
        agent = Agent("Venus")

        continuing_result = InferenceResult(
            content=None,
            elapsed=1.0,
            prompt_tokens=10,
            completion_tokens=0,
            total_tokens=10,
            has_tool_calls=True,
        )

        timeout_error = APITimeoutError(
            request=httpx2.Request(
                "POST", "http://localhost:1000/v1/chat/completions"
            )
        )

        mock_inference = AsyncMock(
            side_effect=[
                timeout_error,
                continuing_result,
                timeout_error,
                continuing_result,
                continuing_result,
            ]
        )

        with (
            patch("agent.generate_response", mock_inference),
            patch("agent.MAX_INFERENCE_CALLS", 3),
            patch("agent.MAX_CONSECUTIVE_FAILURES", 3),
            patch("agent.INFERENCE_RECOVERY_DELAY", 0),
        ):
            session_result = await agent.run_inference_session()

        self.assertEqual(session_result.outcome, SessionOutcome.LIMIT)
        self.assertEqual(mock_inference.await_count, 5)

    async def test_failure_limit(self) -> None:
        agent = Agent("Uranus")

        timeout_error = APITimeoutError(
            request=httpx2.Request(
                "POST", "http://localhost:1000/v1/chat/completions"
            )
        )

        mock_inference = AsyncMock(side_effect=[timeout_error] * 3)

        with (
            patch("agent.generate_response", mock_inference),
            patch("agent.MAX_CONSECUTIVE_FAILURES", 3),
            patch("agent.INFERENCE_RECOVERY_DELAY", 0),
        ):
            session_result = await agent.run_inference_session()

        self.assertEqual(session_result.outcome, SessionOutcome.FAILED)
        self.assertEqual(mock_inference.await_count, 3)

    async def test_continuous_execution(self) -> None:
        agent = Agent("Jupiter")
        session_completed = asyncio.Event()
        session_count = 0

        async def simulate_session() -> InferenceSessionResult:
            nonlocal session_count
            session_count += 1

            if session_count >= 3:
                session_completed.set()

            return InferenceSessionResult(SessionOutcome.COMPLETED)

        mock_session = AsyncMock(side_effect=simulate_session)

        with patch("agent.Agent.run_inference_session", mock_session):
            task = asyncio.create_task(agent.run())

            await asyncio.wait_for(session_completed.wait(), timeout=5)

            task.cancel()

            with self.assertRaises(asyncio.CancelledError):
                await task

        self.assertEqual(mock_session.await_count, 3)
        self.assertTrue(task.cancelled())

    async def test_waiting_outcome(self) -> None:
        agent = Agent("Jupiter")

        mock_response = AsyncMock(
            return_value=InferenceResult(
                has_tool_calls=True,
                wait_duration=10,
                content="",
                elapsed=1,
                prompt_tokens=1,
                completion_tokens=1,
                total_tokens=1,
            )
        )

        with patch("agent.generate_response", mock_response):
            session_result = await agent.run_inference_session()

        self.assertEqual(session_result.wait_duration, 10)
        self.assertEqual(session_result.outcome, SessionOutcome.WAITING)
        self.assertEqual(mock_response.await_count, 1)

    async def test_agent_waiting(self) -> None:
        agent = Agent("Jupiter")

        mock_session = AsyncMock(
            return_value=InferenceSessionResult(
                SessionOutcome.WAITING, wait_duration=10
            )
        )

        mock_sleep = AsyncMock(side_effect=asyncio.CancelledError)

        with (
            patch("agent.Agent.run_inference_session", mock_session),
            patch.object(agent, "wait_for_message", mock_sleep),
            self.assertRaises(asyncio.CancelledError),
        ):
            await agent.run()

        mock_sleep.assert_awaited_once_with(10, report_interruption=True)
