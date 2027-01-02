import asyncio
import logging
from dataclasses import dataclass
from enum import Enum, auto
from json import dumps
from time import monotonic

from openai import (
    APIConnectionError,
    InternalServerError,
    RateLimitError,
)
from openai.types.chat import (
    ChatCompletionFunctionToolParam,
    ChatCompletionMessageParam,
    ChatCompletionUserMessageParam,
)

from config import (
    INFERENCE_RECOVERY_DELAY,
    MAX_CONSECUTIVE_FAILURES,
    MIN_INFERENCE_INTERVAL,
)
from inference import generate_response, log_inference_results
from messages import AgentMessage
from tools import ToolFunction, make_tool_schema, tool_registry, tools

MAX_INFERENCE_CALLS = 10
GLOBAL_SYSTEM_PROMPT = """You are an autonomous agent living in a simulated environment.
You can use available tools to interact with your environment.

Tools are optional capabilities, not objectives.
You do not need to demonstrate their usage

Your name is an identifier and does not imply a personality, role, or objective."""


class SessionOutcome(Enum):
    COMPLETED = auto()
    FAILED = auto()
    LIMIT = auto()
    WAITING = auto()


@dataclass
class InferenceSessionResult:
    outcome: SessionOutcome
    wait_duration: float | None = None


class Agent:
    def __init__(self, name: str) -> None:
        self.name = name
        self.logger = logging.getLogger(self.name)

        self.messages: list[ChatCompletionMessageParam] = [
            {
                "role": "system",
                "content": f"{GLOBAL_SYSTEM_PROMPT}\n\nYour name: {self.name}",
            }
        ]

        self.known_agents: list[str] = []

        self.inbox: asyncio.Queue[AgentMessage] = asyncio.Queue()
        self._last_inference_started: float | None = None

        self.tool_registry = tool_registry.copy()
        self.tool_schemas = tools.copy()

    def register_tool(
        self,
        schema: ChatCompletionFunctionToolParam,
        function: ToolFunction,
    ) -> None:
        name = schema["function"]["name"]

        if name in self.tool_registry:
            raise ValueError("Tool already exists")

        self.tool_registry[name] = function
        self.tool_schemas.append(schema)

    def register_function_tool(
        self, name: str, description: str, function: ToolFunction
    ) -> None:
        schema = make_tool_schema(name, description, function)
        self.register_tool(schema, function)

    def set_known_agents(self, names: list[str]) -> None:
        self.known_agents = [name for name in names if name != self.name]
        self.messages[0] = {
            "role": "system",
            "content": f"""{GLOBAL_SYSTEM_PROMPT.strip()}

Your name is {self.name}.
Other agents: {", ".join(self.known_agents) or "None"}""",
        }

    def add_user_message(self, content: str) -> None:
        user_message: ChatCompletionUserMessageParam = {
            "role": "user",
            "content": content,
        }

        self.messages.append(user_message)

    def add_agent_message(self, message: AgentMessage) -> None:
        content = dumps(
            {
                "event": "agent_message",
                "sender": message.sender,
                "recipients": message.recipients,
                "content": message.content,
                "is_broadcast": message.is_broadcast,
            }
        )

        self.add_user_message(content)

    def process_inbox(self) -> None:
        while not self.inbox.empty():
            message = self.inbox.get_nowait()
            self.add_agent_message(message)
            self.inbox.task_done()

    async def wait_for_message(
        self, seconds: float, *, report_interruption: bool = False
    ) -> None:
        start = monotonic()

        try:
            async with asyncio.timeout(seconds):
                message = await self.inbox.get()
        except TimeoutError:
            return

        if report_interruption:
            elapsed = monotonic() - start
            self.add_user_message(
                dumps(
                    {
                        "event": "wait_interrupted",
                        "requested_seconds": seconds,
                        "elapsed_seconds": elapsed,
                        "reason": "incoming_message",
                    }
                )
            )
            self.logger.info("Wait interrupted after %.2f seconds", elapsed)

        self.add_agent_message(message)
        self.inbox.task_done()

    async def wait_for_inference_slot(self) -> None:
        if self._last_inference_started is None:
            return

        next_start = self._last_inference_started + MIN_INFERENCE_INTERVAL
        while (remaining := next_start - monotonic()) > 0:
            await asyncio.sleep(remaining)

    async def run_inference_session(self) -> InferenceSessionResult:
        self.logger.debug("Starting inference")
        inference_calls = 0
        consecutive_errors = 0
        while True:
            await self.wait_for_inference_slot()
            self.process_inbox()
            self._last_inference_started = monotonic()
            try:
                result = await generate_response(
                    self.messages,
                    self.tool_registry,
                    self.tool_schemas,
                )
            except (
                APIConnectionError,
                InternalServerError,
                RateLimitError,
            ) as error:
                self.logger.warning("%s: %s", type(error).__name__, error)

                consecutive_errors += 1

                if consecutive_errors >= MAX_CONSECUTIVE_FAILURES:
                    self.logger.error(
                        "Maximum consecutive inference failure limit of %s reached",
                        MAX_CONSECUTIVE_FAILURES,
                    )
                    return InferenceSessionResult(SessionOutcome.FAILED)

                await asyncio.sleep(INFERENCE_RECOVERY_DELAY)
                continue

            inference_calls += 1
            consecutive_errors = 0

            log_inference_results(result, self.logger)

            if result.wait_duration is not None:
                return InferenceSessionResult(
                    SessionOutcome.WAITING, wait_duration=result.wait_duration
                )

            if not result.has_tool_calls:
                return InferenceSessionResult(SessionOutcome.COMPLETED)

            if inference_calls >= MAX_INFERENCE_CALLS:
                self.logger.warning(
                    "Maximum iteration limit of %s reached",
                    MAX_INFERENCE_CALLS,
                )
                return InferenceSessionResult(SessionOutcome.LIMIT)

    async def run(self) -> None:
        while True:
            session_result = await self.run_inference_session()

            if session_result.outcome == SessionOutcome.FAILED:
                self.logger.warning("Session failed")
                await asyncio.sleep(5)
            elif (
                session_result.outcome == SessionOutcome.WAITING
                and session_result.wait_duration is not None
            ):
                self.logger.info(
                    "Waiting for %.2f seconds", session_result.wait_duration
                )
                await self.wait_for_message(
                    session_result.wait_duration, report_interruption=True
                )
            else:
                await self.wait_for_message(1)
