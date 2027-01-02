import logging
import time
from dataclasses import dataclass
from typing import cast

from openai import AsyncOpenAI
from openai.types.chat import (
    ChatCompletionAssistantMessageParam,
    ChatCompletionMessageParam,
    ChatCompletionToolMessageParam,
    ChatCompletionToolParam,
)

from config import API_KEY, BASE_URL, INFERENCE_TIMEOUT, MAX_RETRIES, MODEL_ID
from tools import ToolFunction, execute_tool

logger = logging.getLogger(__name__)

client = AsyncOpenAI(
    base_url=BASE_URL,
    api_key=API_KEY,
    timeout=INFERENCE_TIMEOUT,
    max_retries=MAX_RETRIES,
)


@dataclass
class InferenceResult:
    content: str | None
    elapsed: float
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None
    has_tool_calls: bool
    wait_duration: float | None = None

    @property
    def speed(self) -> float | None:
        return (
            self.completion_tokens / self.elapsed
            if (self.completion_tokens is not None and self.elapsed > 0)
            else None
        )


async def generate_response(
    messages: list[ChatCompletionMessageParam],
    registry: dict[str, ToolFunction],
    schemas: list[ChatCompletionToolParam],
) -> InferenceResult:
    start = time.perf_counter()

    response = await client.chat.completions.create(
        model=MODEL_ID,
        messages=messages,
        tools=schemas,
        tool_choice="auto",
    )

    elapsed = time.perf_counter() - start

    message = response.choices[0].message
    logger.debug(message.model_dump_json(indent=2))

    usage = response.usage

    assistant_message = cast(
        ChatCompletionAssistantMessageParam,
        message.to_dict(),
    )

    messages.append(assistant_message)

    wait_duration: float | None = None

    if message.tool_calls:
        for tool_call in message.tool_calls:
            if tool_call.type != "function":
                continue

            tool_result = execute_tool(
                tool_call.function.name,
                tool_call.function.arguments,
                registry,
            )

            tool_message: ChatCompletionToolMessageParam = {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result.content,
            }

            if tool_result.wait_duration is not None:
                wait_duration = max(
                    wait_duration or 0, tool_result.wait_duration
                )

            messages.append(tool_message)

    return InferenceResult(
        content=message.content,
        elapsed=elapsed,
        prompt_tokens=usage.prompt_tokens if usage else None,
        completion_tokens=usage.completion_tokens if usage else None,
        total_tokens=usage.total_tokens if usage else None,
        has_tool_calls=bool(message.tool_calls),
        wait_duration=wait_duration,
    )


def log_inference_results(
    result: InferenceResult,
    logger: logging.Logger,
) -> None:

    if result.content and result.content.strip():
        logger.info(result.content)
    logger.debug("Inference time: %.2fs", result.elapsed)
    logger.debug("Input tokens: %s", result.prompt_tokens)
    logger.debug("Output tokens: %s", result.completion_tokens)
    logger.debug("Total tokens: %s", result.total_tokens)

    speed = result.speed

    if speed is not None:
        logger.debug("Effective speed: %s tokens/s", speed)
    else:
        logger.debug("Effective speed: unavailable")

    if result.wait_duration is not None:
        logger.debug("Wait duration: %.2f", result.wait_duration)
