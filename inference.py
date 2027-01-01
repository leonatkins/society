import time
from dataclasses import dataclass
from typing import cast

from openai import AsyncOpenAI
from openai.types.chat import (
    ChatCompletionAssistantMessageParam,
    ChatCompletionMessageParam,
    ChatCompletionToolMessageParam,
)

from config import API_KEY, BASE_URL, INFERENCE_TIMEOUT, MAX_RETRIES, MODEL_ID
from tools import execute_tool, tools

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
) -> InferenceResult:
    start = time.perf_counter()

    response = await client.chat.completions.create(
        model=MODEL_ID,
        messages=messages,
        tools=tools,
        tool_choice="auto",
    )

    elapsed = time.perf_counter() - start

    message = response.choices[0].message
    print(message.model_dump_json(indent=2))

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
                tool_call.function.name, tool_call.function.arguments
            )

            tool_message: ChatCompletionToolMessageParam = {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result.content,
            }

            if tool_result.wait_duration is not None:
                wait_duration = max(wait_duration or 0, tool_result.wait_duration)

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


def print_full_result(result: InferenceResult) -> None:
    tokens = result.completion_tokens
    elapsed = result.elapsed

    print(result.content)
    print(f"\nInference time: {elapsed:.2f}s")
    print(f"Input tokens: {result.prompt_tokens}")
    print(f"Output tokens: {tokens}")
    print(f"Total tokens: {result.total_tokens}")
    print(
        f"Wait duration: {result.wait_duration}{('s' if result.wait_duration else '')}"
    )

    speed = result.speed

    if speed is not None:
        print(f"Effective speed: {speed:.2f} tokens/s")
    else:
        print("Effective speed: unavailable")
