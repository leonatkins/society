import inspect
import math
from dataclasses import dataclass
from datetime import datetime
from json import JSONDecodeError, loads

from openai.types.chat import ChatCompletionToolParam


@dataclass
class ToolResult:
    content: str
    wait_duration: float | None = None


def get_current_time() -> str:
    return datetime.now().isoformat()


def wait(seconds: float) -> ToolResult:
    if type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds <= 0:
        return ToolResult("Wait failed: duration must be a positive finite number.")

    return ToolResult(f"Wait confirmed: {seconds:.2f} seconds.", wait_duration=seconds)


tool_registry = {"get_current_time": get_current_time, "wait": wait}


tools: list[ChatCompletionToolParam] = [
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Retrieve the current local date and time.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "wait",
            "description": "Pause autonomous activity for the specified duration",
            "parameters": {
                "type": "object",
                "properties": {
                    "seconds": {
                        "type": "number",
                        "description": "Duration to wait in seconds",
                        "exclusiveMinimum": 0,
                    }
                },
                "required": ["seconds"],
                "additionalProperties": False,
            },
        },
    },
]


def execute_tool(name: str, raw_arguments: str) -> ToolResult:
    try:
        arguments = loads(raw_arguments)
    except JSONDecodeError as error:
        return ToolResult(f"Tool execution failed (JSONDecodeError): {error}")

    if not isinstance(arguments, dict):
        return ToolResult("Tool execution failed: Arguments are not a dictionary")

    if name not in tool_registry:
        return ToolResult(
            f"Tool execution failed: Tool ({name}) does not exist in registry"
        )

    function = tool_registry[name]

    signature = inspect.signature(function)

    try:
        signature.bind(**arguments)
    except TypeError as error:
        return ToolResult(f"Tool execution failed (TypeError): {error}")

    function_result = function(**arguments)

    return (
        function_result
        if isinstance(function_result, ToolResult)
        else ToolResult(function_result)
    )
