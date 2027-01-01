import asyncio
from dataclasses import dataclass
from enum import Enum, auto

from openai import (
    APIConnectionError,
    InternalServerError,
    RateLimitError,
)
from openai.types.chat import ChatCompletionMessageParam, ChatCompletionUserMessageParam

from config import INFERENCE_RECOVERY_DELAY, MAX_CONSECUTIVE_FAILURES
from inference import generate_response, print_full_result

MAX_INFERENCE_CALLS = 10
GLOBAL_SYSTEM_PROMPT = """
You are an autonomous agent living in a simulated environment.
You can use available tools to interact with your environment.

Tools are optional capabilities, not objectives.
You do not need to demonstrate their usage.
"""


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

        self.messages: list[ChatCompletionMessageParam] = [
            {
                "role": "system",
                "content": f"{GLOBAL_SYSTEM_PROMPT}\n\nYour name is {self.name}.",
            }
        ]

    def add_user_message(self, content: str) -> None:
        user_message: ChatCompletionUserMessageParam = {
            "role": "user",
            "content": content,
        }

        self.messages.append(user_message)

    async def run_inference_session(self) -> InferenceSessionResult:
        print(f"[{self.name}] Starting inference")
        inference_calls = 0
        consecutive_errors = 0
        while True:
            try:
                result = await generate_response(self.messages)
            except (
                APIConnectionError,
                InternalServerError,
                RateLimitError,
            ) as error:
                print(f"[{self.name}] {type(error).__name__}: {error}")

                consecutive_errors += 1

                if consecutive_errors >= MAX_CONSECUTIVE_FAILURES:
                    print(
                        f"[{self.name}] Maximum consecutive inference failure limit of {MAX_CONSECUTIVE_FAILURES} reached"
                    )
                    return InferenceSessionResult(SessionOutcome.FAILED)

                await asyncio.sleep(INFERENCE_RECOVERY_DELAY)
                continue

            inference_calls += 1
            consecutive_errors = 0

            print_full_result(result)

            if result.wait_duration is not None:
                return InferenceSessionResult(
                    SessionOutcome.WAITING, wait_duration=result.wait_duration
                )

            if not result.has_tool_calls:
                return InferenceSessionResult(SessionOutcome.COMPLETED)

            if inference_calls >= MAX_INFERENCE_CALLS:
                print(
                    f"[{self.name}] Maximum iteration limit of {MAX_INFERENCE_CALLS} reached"
                )
                return InferenceSessionResult(SessionOutcome.LIMIT)

    async def run(self) -> None:
        while True:
            session_result = await self.run_inference_session()

            if session_result.outcome == SessionOutcome.FAILED:
                print(f"[{self.name}] Session failed")
                await asyncio.sleep(5)
            elif (
                session_result.outcome == SessionOutcome.WAITING
                and session_result.wait_duration is not None
            ):
                print(
                    f"[{self.name}] Waiting for {session_result.wait_duration:.2f} seconds"
                )
                await asyncio.sleep(session_result.wait_duration)
            else:
                await asyncio.sleep(1)
