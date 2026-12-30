import inspect
from datetime import datetime
from json import JSONDecodeError, loads

from openai.types.chat import ChatCompletionToolParam


def get_current_time() -> str:
    return datetime.now().isoformat()


tool_registry = {"get_current_time": get_current_time}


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
    }
]


def execute_tool(name: str, raw_arguments: str) -> str:
    try:
        arguments = loads(raw_arguments)
    except JSONDecodeError as error:
        return f"Tool execution failed (JSONDecodeError): {error}"

    if not isinstance(arguments, dict):
        return "Tool execution failed: Arguments are not a dictionary"

    if name not in tool_registry:
        return f"Tool execution failed: Tool ({name}) does not exist in registry"

    function = tool_registry[name]

    signature = inspect.signature(function)

    try:
        signature.bind(**arguments)
    except TypeError as error:
        return f"Tool execution failed (TypeError): {error}"

    return function(**arguments)
