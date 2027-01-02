import inspect
import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from json import JSONDecodeError, loads
from typing import Annotated, get_args, get_origin

from openai.types.chat import (
    ChatCompletionFunctionToolParam,
    ChatCompletionToolParam,
)


@dataclass
class ToolResult:
    content: str
    wait_duration: float | None = None


type ToolFunction = Callable[..., str | ToolResult]


JSON_SCHEMA_TYPES = {
    str: "string",
    int: "integer",
    float: "number",
    bool: "boolean",
}


def make_tool_schema(
    name: str,
    description: str,
    function: ToolFunction,
) -> ChatCompletionFunctionToolParam:
    signature = inspect.signature(function, eval_str=True)
    properties: dict[str, dict[str, str]] = {}
    required: list[str] = []

    for parameter_name, parameter in signature.parameters.items():
        if parameter.kind not in (
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.KEYWORD_ONLY,
        ):
            raise TypeError(f"Unsupported parameter: {parameter_name}")

        annotation = parameter.annotation
        parameter_description: str | None = None

        if get_origin(annotation) is Annotated:
            annotation, *metadata = get_args(annotation)

            if len(metadata) != 1 or not isinstance(metadata[0], str):
                raise TypeError(f"Invalid description for {parameter_name}")

            parameter_description = metadata[0]

        json_type = JSON_SCHEMA_TYPES.get(annotation)

        if json_type is None:
            raise TypeError(f"Unsupported type for {parameter_name}")

        properties[parameter_name] = {"type": json_type}

        if parameter_description is not None:
            properties[parameter_name]["description"] = parameter_description

        if parameter.default is inspect.Parameter.empty:
            required.append(parameter_name)

    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": False,
            },
        },
    }


def get_current_time() -> str:
    return datetime.now().isoformat()


def wait(seconds: float) -> ToolResult:
    if (
        type(seconds) not in (int, float)
        or not math.isfinite(seconds)
        or seconds <= 0
    ):
        return ToolResult(
            "Wait failed: duration must be a positive finite number."
        )

    return ToolResult(
        f"Wait confirmed: {seconds:.2f} seconds.", wait_duration=seconds
    )


tool_registry: dict[str, ToolFunction] = {
    "get_current_time": get_current_time,
    "wait": wait,
}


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


def execute_tool(
    name: str,
    raw_arguments: str,
    registry: dict[str, ToolFunction],
) -> ToolResult:
    try:
        arguments = loads(raw_arguments)
    except JSONDecodeError as error:
        return ToolResult(f"Tool execution failed (JSONDecodeError): {error}")

    if not isinstance(arguments, dict):
        return ToolResult(
            "Tool execution failed: Arguments are not a dictionary"
        )

    if name not in registry:
        return ToolResult(
            f"Tool execution failed: Tool ({name}) does not exist in registry"
        )

    function = registry[name]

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
