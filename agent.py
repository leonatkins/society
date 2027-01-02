import asyncio
import logging
from dataclasses import dataclass
from enum import Enum, auto
from json import dumps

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

from config import INFERENCE_RECOVERY_DELAY, MAX_CONSECUTIVE_FAILURES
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
                "content": message.content,
            }
        )

        self.messages.append(
            {
                "role": "user",
                "content": content,
            }
        )

    def process_inbox(self) -> None:
        while not self.inbox.empty():
            message = self.inbox.get_nowait()
            self.add_agent_message(message)
            self.inbox.task_done()

    async def run_inference_session(self) -> InferenceSessionResult:
        self.process_inbox()
        self.logger.debug("Starting inference")
        inference_calls = 0
        consecutive_errors = 0
        while True:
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
                await asyncio.sleep(session_result.wait_duration)
            else:
                await asyncio.sleep(1)
