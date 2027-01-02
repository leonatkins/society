import unittest
from json import loads
from unittest.mock import AsyncMock, Mock, patch

from openai.types.chat import ChatCompletion, ChatCompletionFunctionToolParam

from agent import Agent, SessionOutcome
from inference import generate_response
from society import Society
from tools import tool_registry, tools


class TestInference(unittest.IsolatedAsyncioTestCase):
    async def test_agent_message_inference_pipeline(self) -> None:
        society = Society()
        jupiter = Agent("Jupiter")
        saturn = Agent("Saturn")
        society.register_agent(jupiter, "cyan")
        society.register_agent(saturn, "yellow")
        jupiter.add_user_message("Send Saturn a greeting")

        tool_response = ChatCompletion.model_validate(
            {
                "id": "send-completion",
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
                                    "id": "send-call",
                                    "type": "function",
                                    "function": {
                                        "name": "send_message",
                                        "arguments": '{"recipient": "Saturn", "content": "Hello!"}',
                                    },
                                }
                            ],
                        },
                    }
                ],
            }
        )
        final_response = ChatCompletion.model_validate(
            {
                "id": "final-completion",
                "object": "chat.completion",
                "created": 0,
                "model": "test-model",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": "Done"},
                    }
                ],
            }
        )
        mock_create = AsyncMock(side_effect=[tool_response, final_response, final_response])

        with patch("inference.client.chat.completions.create", mock_create):
            sender_result = await jupiter.run_inference_session()
            self.assertEqual(saturn.inbox.qsize(), 1)
            self.assertEqual(len(saturn.messages), 1)
            receiver_result = await saturn.run_inference_session()

        self.assertEqual(sender_result.outcome, SessionOutcome.COMPLETED)
        self.assertEqual(receiver_result.outcome, SessionOutcome.COMPLETED)
        self.assertIn(
            {
                "role": "tool",
                "tool_call_id": "send-call",
                "content": "Message delivered to Saturn",
            },
            jupiter.messages,
        )
        received_message = saturn.messages[1]
        self.assertEqual(received_message.get("role"), "user")
        content = received_message.get("content")
        self.assertIsInstance(content, str)
        self.assertEqual(
            loads(str(content)),
            {"event": "agent_message", "sender": "Jupiter", "content": "Hello!"},
        )
        self.assertTrue(saturn.inbox.empty())
        self.assertTrue(jupiter.inbox.empty())
        self.assertEqual(mock_create.await_count, 3)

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
            result = await generate_response([], tool_registry, tools)

        self.assertEqual(result.wait_duration, 10)

    async def test_individual_tool_registries(self) -> None:
        jupiter = Agent("Jupiter")
        saturn = Agent("Saturn")
        schema: ChatCompletionFunctionToolParam = {
            "type": "function",
            "function": {"name": "identify"},
        }
        identify_jupiter = Mock(return_value="Jupiter")
        identify_saturn = Mock(return_value="Saturn")
        jupiter.register_tool(schema, identify_jupiter)
        saturn.register_tool(schema, identify_saturn)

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
                                    "id": "identify-call",
                                    "type": "function",
                                    "function": {
                                        "name": "identify",
                                        "arguments": "{}",
                                    },
                                }
                            ],
                        },
                    }
                ],
            }
        )
        mock_create = AsyncMock(return_value=response)

        with patch("inference.client.chat.completions.create", mock_create):
            for agent in (jupiter, saturn):
                await generate_response(
                    agent.messages, agent.tool_registry, agent.tool_schemas
                )

        identify_jupiter.assert_called_once_with()
        identify_saturn.assert_called_once_with()
        self.assertEqual(jupiter.messages[-1].get("role"), "tool")
        self.assertEqual(saturn.messages[-1].get("role"), "tool")
        self.assertEqual(jupiter.messages[-1].get("content"), "Jupiter")
        self.assertEqual(saturn.messages[-1].get("content"), "Saturn")
        self.assertIs(
            mock_create.await_args_list[0].kwargs["tools"],
            jupiter.tool_schemas,
        )
        self.assertIs(
            mock_create.await_args_list[1].kwargs["tools"], saturn.tool_schemas
        )
