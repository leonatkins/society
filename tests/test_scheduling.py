import asyncio
import unittest
from json import loads
from unittest.mock import AsyncMock, patch

from agent import Agent, SessionOutcome
from inference import InferenceResult
from messages import AgentMessage


def inference_result(
    *, has_tools: bool = False, wait: float | None = None
) -> InferenceResult:
    return InferenceResult(
        content=None,
        elapsed=0,
        prompt_tokens=0,
        completion_tokens=0,
        total_tokens=0,
        has_tool_calls=has_tools,
        wait_duration=wait,
    )


def event_payloads(agent: Agent) -> list[dict]:
    events = []
    for message in agent.messages:
        content = message.get("content")
        if message["role"] == "user" and isinstance(content, str):
            events.append(loads(content))
    return events


class TestInterruptibleWaiting(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.enterContext(patch("agent.MIN_INFERENCE_INTERVAL", 0.0))
        self.agent = Agent("Saturn")
        self.message = AgentMessage("Jupiter", ("Saturn", "Mars"), "Hello!")

    async def test_timeout_without_message(self) -> None:
        original_history = self.agent.messages.copy()

        await self.agent.wait_for_message(0.01, report_interruption=True)

        self.assertEqual(self.agent.messages, original_history)
        self.assertTrue(self.agent.inbox.empty())

    async def test_pending_messages_interrupt_wait_and_preserve_order(self) -> None:
        self.agent.inbox.put_nowait(self.message)
        self.agent.inbox.put_nowait(AgentMessage("Mars", ("Saturn",), "Second"))

        with patch("agent.monotonic", side_effect=[100.0, 100.25]):
            await asyncio.wait_for(self.agent.wait_for_message(60, report_interruption=True), timeout=1)
        self.agent.process_inbox()
        await asyncio.wait_for(self.agent.inbox.join(), timeout=1)

        events = event_payloads(self.agent)
        self.assertEqual(events[0], {
            "event": "wait_interrupted", "requested_seconds": 60,
            "elapsed_seconds": 0.25, "reason": "incoming_message",
        })
        self.assertEqual(events[1]["recipients"], ["Saturn", "Mars"])
        self.assertEqual([event["content"] for event in events[1:]], ["Hello!", "Second"])
        self.assertTrue(self.agent.inbox.empty())

    async def test_idle_wait_wakes_without_interruption_event(self) -> None:
        task = asyncio.create_task(self.agent.wait_for_message(60))
        await asyncio.sleep(0)
        self.agent.inbox.put_nowait(self.message)
        await asyncio.wait_for(task, timeout=1)

        self.assertEqual([event["event"] for event in event_payloads(self.agent)], ["agent_message"])
        await asyncio.wait_for(self.agent.inbox.join(), timeout=1)

    async def test_cancellation_does_not_consume_later_messages(self) -> None:
        task = asyncio.create_task(self.agent.wait_for_message(60, report_interruption=True))
        await asyncio.sleep(0)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task

        self.agent.inbox.put_nowait(self.message)
        self.agent.process_inbox()
        await asyncio.wait_for(self.agent.inbox.join(), timeout=1)
        self.assertEqual([event["event"] for event in event_payloads(self.agent)], ["agent_message"])

    async def test_explicit_wait_resumes_inference_on_arrival(self) -> None:
        first_inference = asyncio.Event()
        resumed = asyncio.Event()
        calls = 0

        async def simulate_inference(*args) -> InferenceResult:
            nonlocal calls
            calls += 1
            if calls == 1:
                first_inference.set()
                return inference_result(has_tools=True, wait=60)
            events = event_payloads(self.agent)
            self.assertEqual([event["event"] for event in events], ["wait_interrupted", "agent_message"])
            self.assertEqual(events[-1]["content"], "Hello!")
            resumed.set()
            return inference_result()

        with patch("agent.generate_response", AsyncMock(side_effect=simulate_inference)):
            task = asyncio.create_task(self.agent.run())
            try:
                await asyncio.wait_for(first_inference.wait(), timeout=1)
                self.agent.inbox.put_nowait(self.message)
                await asyncio.wait_for(resumed.wait(), timeout=1)
            finally:
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task

        self.assertEqual(calls, 2)

    async def test_message_during_inference_is_processed_at_next_boundary(self) -> None:
        started = asyncio.Event()
        release = asyncio.Event()
        calls = 0

        async def simulate_inference(*args) -> InferenceResult:
            nonlocal calls
            calls += 1
            if calls == 1:
                started.set()
                await release.wait()
                self.assertEqual(event_payloads(self.agent), [])
                return inference_result(has_tools=True)
            self.assertEqual(event_payloads(self.agent)[0]["content"], "Hello!")
            return inference_result()

        with patch("agent.generate_response", AsyncMock(side_effect=simulate_inference)):
            task = asyncio.create_task(self.agent.run_inference_session())
            try:
                await asyncio.wait_for(started.wait(), timeout=1)
                self.agent.inbox.put_nowait(self.message)
                self.assertEqual(self.agent.inbox.qsize(), 1)
                self.assertEqual(event_payloads(self.agent), [])
                release.set()
                result = await asyncio.wait_for(task, timeout=1)
            finally:
                if not task.done():
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)

        self.assertEqual(result.outcome, SessionOutcome.COMPLETED)
        self.assertEqual(calls, 2)


class TestInferencePacing(unittest.IsolatedAsyncioTestCase):
    async def test_independent_intervals_across_sessions_and_tool_followups(self) -> None:
        jupiter = Agent("Jupiter")
        saturn = Agent("Saturn")
        now = 0.0
        starts: list[tuple[str, float]] = []

        async def advance_time(seconds: float) -> None:
            nonlocal now
            now += seconds

        async def simulate_inference(messages, registry, schemas) -> InferenceResult:
            name = "Jupiter" if messages is jupiter.messages else "Saturn"
            starts.append((name, now))
            return inference_result(has_tools=len(starts) == 1)

        with (
            patch("agent.MIN_INFERENCE_INTERVAL", 5.0),
            patch("agent.monotonic", side_effect=lambda: now),
            patch("agent.asyncio.sleep", AsyncMock(side_effect=advance_time)) as sleep,
            patch("agent.generate_response", AsyncMock(side_effect=simulate_inference)),
        ):
            await jupiter.run_inference_session()
            await saturn.run_inference_session()
            await jupiter.run_inference_session()

        self.assertEqual(starts, [("Jupiter", 0.0), ("Jupiter", 5.0), ("Saturn", 5.0), ("Jupiter", 10.0)])
        self.assertEqual(sleep.await_count, 2)

    async def test_long_inference_needs_no_extra_pacing_delay(self) -> None:
        agent = Agent("Jupiter")
        now = 0.0

        async def simulate_inference(*args) -> InferenceResult:
            nonlocal now
            now += 8.0
            return inference_result()

        with (
            patch("agent.MIN_INFERENCE_INTERVAL", 5.0),
            patch("agent.monotonic", side_effect=lambda: now),
            patch("agent.asyncio.sleep", AsyncMock()) as sleep,
            patch("agent.generate_response", AsyncMock(side_effect=simulate_inference)),
        ):
            await agent.run_inference_session()
            await agent.run_inference_session()

        sleep.assert_not_awaited()

    async def test_messages_received_while_pacing_cannot_bypass_interval(self) -> None:
        agent = Agent("Saturn")
        now = 0.0
        starts: list[float] = []

        async def advance_time(seconds: float) -> None:
            nonlocal now
            agent.inbox.put_nowait(AgentMessage("Jupiter", ("Saturn",), "Hello!"))
            now += seconds

        async def simulate_inference(*args) -> InferenceResult:
            starts.append(now)
            if len(starts) == 2:
                self.assertEqual(event_payloads(agent)[0]["content"], "Hello!")
            return inference_result()

        with (
            patch("agent.MIN_INFERENCE_INTERVAL", 5.0),
            patch("agent.monotonic", side_effect=lambda: now),
            patch("agent.asyncio.sleep", AsyncMock(side_effect=advance_time)),
            patch("agent.generate_response", AsyncMock(side_effect=simulate_inference)),
        ):
            await agent.run_inference_session()
            await agent.run_inference_session()

        self.assertEqual(starts, [0.0, 5.0])
