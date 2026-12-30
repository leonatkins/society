from openai.types.chat import ChatCompletionMessageParam, ChatCompletionUserMessageParam

from inference import generate_response, print_full_result

MAX_INFERENCE_CALLS = 10
GLOBAL_SYSTEM_PROMPT = """
You are an autonomous agent living in a simulated environment.
You can use available tools to interact with your environment.

Tools are optional capabilities, not objectives.
You do not need to demonstrate their usage.
"""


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

    async def run_inference_loop(self) -> None:
        print(f"[{self.name}] Starting inference")
        for _ in range(MAX_INFERENCE_CALLS):
            result = await generate_response(self.messages)
            print_full_result(result)

            if not result.has_tool_calls:
                break
        else:
            print(f"Maximum iteration limit of {MAX_INFERENCE_CALLS} reached.")
