import json
import os
import time
from dataclasses import dataclass
from typing import cast

from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import (
    ChatCompletionAssistantMessageParam,
    ChatCompletionMessageParam,
    ChatCompletionToolMessageParam,
)

from tools import tool_registry, tools

load_dotenv()

client = OpenAI(
    base_url=os.environ["LM_STUDIO_BASE_URL"],
    api_key=os.environ["LM_STUDIO_API_KEY"],
)

models = client.models.list()
model_id = models.data[0].id


@dataclass
class InferenceResult:
    content: str | None
    elapsed: float
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None
    has_tool_calls: bool

    @property
    def speed(self) -> float | None:
        return (
            self.completion_tokens / self.elapsed
            if (self.completion_tokens is not None and self.elapsed > 0)
            else None
        )


def generate_response(
    messages: list[ChatCompletionMessageParam],
) -> InferenceResult:
    start = time.perf_counter()

    response = client.chat.completions.create(
        model=model_id,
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

    if message.tool_calls:
        for tool_call in message.tool_calls:
            if tool_call.type != "function":
                continue

            name = tool_call.function.name
            arguments = json.loads(tool_call.function.arguments)

            function = tool_registry[name]
            result = function(**arguments)

            tool_message: ChatCompletionToolMessageParam = {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            }

            messages.append(tool_message)

    return InferenceResult(
        content=message.content,
        elapsed=elapsed,
        prompt_tokens=usage.prompt_tokens if usage else None,
        completion_tokens=usage.completion_tokens if usage else None,
        total_tokens=usage.total_tokens if usage else None,
        has_tool_calls=bool(message.tool_calls),
    )


def print_full_result(result: InferenceResult) -> None:
    tokens = result.completion_tokens
    elapsed = result.elapsed

    print(result.content)
    print(f"\nInference time: {elapsed:.2f}s")
    print(f"Input tokens: {result.prompt_tokens}")
    print(f"Output tokens: {tokens}")
    print(f"Total tokens: {result.total_tokens}")

    speed = result.speed

    if speed is not None:
        print(f"Effective speed: {speed:.2f} tokens/s")
    else:
        print("Effective speed: unavailable")
