import unittest
from unittest.mock import AsyncMock, patch

from openai.types.chat import ChatCompletion

from inference import generate_response


class TestInference(unittest.IsolatedAsyncioTestCase):
    async def test_wait_duration_aggregation(self) -> None:
        response = ChatCompletion.model_validate(
            {
                "id": "test-completion",
                "object": "chat.completion",
                "created": 0,
                "model": "test-model",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "tool_calls",
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {
                                        "name": "wait",
                                        "arguments": '{"seconds": 5}',
                                    },
                                },
                                {
                                    "id": "call_2",
                                    "type": "function",
                                    "function": {
                                        "name": "wait",
                                        "arguments": '{"seconds": 10}',
                                    },
                                },
                                {
                                    "id": "call_3",
                                    "type": "function",
                                    "function": {
                                        "name": "get_current_time",
                                        "arguments": "{}",
                                    },
                                },
                            ],
                        },
                    },
                ],
            }
        )

        mock_create = AsyncMock(return_value=response)

        with patch("inference.client.chat.completions.create", mock_create):
            response = await generate_response([])

        self.assertEqual(response.wait_duration, 10)
