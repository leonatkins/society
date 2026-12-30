from datetime import datetime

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
