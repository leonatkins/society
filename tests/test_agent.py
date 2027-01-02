import asyncio
import unittest
from unittest.mock import AsyncMock, patch

import httpx2
from openai import APITimeoutError
from openai.types.chat import ChatCompletionMessageParam

from agent import GLOBAL_SYSTEM_PROMPT, Agent, InferenceSessionResult, SessionOutcome
from inference import InferenceResult


class TestAgentKnowledge(unittest.TestCase):
    def test_known_agents_excludes_self(self) -> None:
        agent = Agent("Jupiter")
        agent.set_known_agents(["Jupiter", "Saturn", "Mars", "Neptune"])

        self.assertEqual(agent.known_agents, ["Saturn", "Mars", "Neptune"])
        self.assertEqual(agent.messages[0]["role"], "system")
        self.assertIn(GLOBAL_SYSTEM_PROMPT.strip(), agent.messages[0]["content"])
        self.assertIn("Your name is Jupiter.", agent.messages[0]["content"])
        self.assertIn("Other agents: Saturn, Mars, Neptune", agent.messages[0]["content"])

    def test_known_agents_replaces_previous_roster(self) -> None:
        agent = Agent("Jupiter")
        agent.add_user_message("Hello!")
        original_user_message = agent.messages[1]

        agent.set_known_agents(["Jupiter", "Saturn"])
        agent.set_known_agents(["Jupiter", "Mars"])

        self.assertEqual(agent.known_agents, ["Mars"])
        self.assertIn("Other agents: Mars", agent.messages[0]["content"])
        self.assertNotIn("Saturn", agent.messages[0]["content"])
        self.assertEqual(len(agent.messages), 2)
        self.assertIs(agent.messages[1], original_user_message)

    def test_known_agents_empty_roster(self) -> None:
        agent = Agent("Jupiter")
        agent.set_known_agents(["Jupiter"])

        self.assertEqual(agent.known_agents, [])
        self.assertIn("Other agents: None", agent.messages[0]["content"])


class TestAgent(unittest.IsolatedAsyncioTestCase):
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
            request=httpx2.Request("POST", "http://localhost:1234/v1/chat/completions")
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
            request=httpx2.Request("POST", "http://localhost:1010/v1/chat/completions")
        )

        execution_order: list[str] = []

        def simulate_inference(
            messages: list[ChatCompletionMessageParam],
        ) -> InferenceResult:
            nonlocal jupiter_failed

            if messages is jupiter.messages:
                if not jupiter_failed:
                    jupiter_failed = True
                    execution_order.append("Jupiter failed")
                    raise timeout_error

                execution_order.append("Jupiter recovered")

            elif messages is saturn.messages:
                execution_order.append("Saturn succeeded")

            return final_result

        mock_inference = AsyncMock(side_effect=simulate_inference)

        with (
            patch("agent.generate_response", mock_inference),
            patch("agent.MAX_CONSECUTIVE_FAILURES", 3),
            patch("agent.INFERENCE_RECOVERY_DELAY", 0.01),
        ):
            jupiter_session_result, saturn_session_result = await asyncio.gather(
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

        self.assertEqual(jupiter_session_result.outcome, SessionOutcome.COMPLETED)
        self.assertEqual(saturn_session_result.outcome, SessionOutcome.COMPLETED)
        self.assertEqual(mock_inference.await_count, 3)

    async def test_cancellation(self) -> None:
        agent = Agent("Neptune")
        inference_started = asyncio.Event()

        async def simulate_inference(
            messages: list[ChatCompletionMessageParam],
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
            request=httpx2.Request("POST", "http://localhost:1000/v1/chat/completions")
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
            request=httpx2.Request("POST", "http://localhost:1000/v1/chat/completions")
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
            patch("agent.asyncio.sleep", mock_sleep),
            self.assertRaises(asyncio.CancelledError),
        ):
            await agent.run()

        mock_sleep.assert_awaited_once_with(10)
