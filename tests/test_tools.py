import unittest
from functools import partial
from typing import Annotated

from tools import ToolResult, execute_tool, make_tool_schema, tool_registry


class TestToolSchema(unittest.TestCase):
    def test_scalar_parameters_and_defaults(self) -> None:
        def sample(
            text: str, count: int, duration: float = 1.0, *, enabled: bool = True
        ) -> str:
            return str((text, count, duration, enabled))

        schema = make_tool_schema("sample", "Example tool", sample)

        self.assertEqual(
            schema,
            {
                "type": "function",
                "function": {
                    "name": "sample",
                    "description": "Example tool",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string"},
                            "count": {"type": "integer"},
                            "duration": {"type": "number"},
                            "enabled": {"type": "boolean"},
                        },
                        "required": ["text", "count"],
                        "additionalProperties": False,
                    },
                },
            },
        )

    def test_parameter_descriptions(self) -> None:
        def sample(recipient: Annotated[str, "Receiving agent"], count: int) -> str:
            return recipient * count

        schema = make_tool_schema("sample", "Example tool", sample)

        self.assertEqual(
            schema["function"].get("parameters"),
            {
                "type": "object",
                "properties": {
                    "recipient": {"type": "string", "description": "Receiving agent"},
                    "count": {"type": "integer"},
                },
                "required": ["recipient", "count"],
                "additionalProperties": False,
            },
        )

    def test_bound_sender_is_excluded(self) -> None:
        def sample(
            sender: str, recipient: Annotated[str, "Receiving agent"], content: str
        ) -> str:
            return f"{sender} to {recipient}: {content}"

        bound_function = partial(sample, "Jupiter")
        schema = make_tool_schema("send_message", "Send a message", bound_function)

        self.assertEqual(
            schema["function"].get("parameters"),
            {
                "type": "object",
                "properties": {
                    "recipient": {"type": "string", "description": "Receiving agent"},
                    "content": {"type": "string"},
                },
                "required": ["recipient", "content"],
                "additionalProperties": False,
            },
        )

    def test_no_parameters(self) -> None:
        def sample() -> str:
            return "Hello!"

        schema = make_tool_schema("sample", "Example tool", sample)

        self.assertEqual(
            schema["function"].get("parameters"),
            {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        )

    def test_list_parameter_schema(self) -> None:
        def sample(names: Annotated[list[str], "Agent names"], counts: list[int]) -> str:
            return str((names, counts))

        schema = make_tool_schema("sample", "Example tool", sample)

        self.assertEqual(schema["function"].get("parameters"), {
            "type": "object",
            "properties": {
                "names": {"type": "array", "items": {"type": "string"}, "description": "Agent names"},
                "counts": {"type": "array", "items": {"type": "integer"}},
            },
            "required": ["names", "counts"],
            "additionalProperties": False,
        })

    def test_unsupported_annotation(self) -> None:
        def sample(values: list[dict[str, str]]) -> str:
            return str(values)

        with self.assertRaises(TypeError):
            make_tool_schema("sample", "Example tool", sample)

    def test_invalid_parameter_kinds(self) -> None:
        def positional_only(value: str, /) -> str:
            return value

        def variable_positional(*values: str) -> str:
            return ", ".join(values)

        def variable_keyword(**values: str) -> str:
            return ", ".join(values.values())

        for function in (positional_only, variable_positional, variable_keyword):
            with self.subTest(function=function.__name__):
                with self.assertRaises(TypeError):
                    make_tool_schema("sample", "Example tool", function)

    def test_invalid_description_metadata(self) -> None:
        def sample(value: Annotated[str, 123]) -> str:
            return value

        with self.assertRaises(TypeError):
            make_tool_schema("sample", "Example tool", sample)


class TestTools(unittest.TestCase):
    def test_valid_tool(self) -> None:
        tool_result = execute_tool("get_current_time", "{}", tool_registry)

        self.assertIsInstance(tool_result, ToolResult)
        self.assertIsNone(tool_result.wait_duration)

    def test_malformed_json(self) -> None:
        tool_result = execute_tool("get_current_time", "{", tool_registry)

        self.assertIn("JSONDecodeError", tool_result.content)

    def test_invalid_dictionary_arguments(self) -> None:
        tool_result = execute_tool("get_current_time", "[]", tool_registry)

        self.assertIn("not a dictionary", tool_result.content)

    def test_unknown_tool(self) -> None:
        tool_result = execute_tool("eat_chocolate", "{}", tool_registry)

        self.assertIn("does not exist", tool_result.content)

    def test_unexpected_argument(self) -> None:
        tool_result = execute_tool("get_current_time", '{"x": 1}', tool_registry)

        self.assertIn("TypeError", tool_result.content)

    def test_invalid_wait_duration(self) -> None:
        invalid_arguments = [
            '{"seconds": -1}',
            '{"seconds": 0}',
            '{"seconds": "hello"}',
            '{"seconds": true}',
            '{"seconds": 1e309}',
        ]

        for arguments in invalid_arguments:
            with self.subTest(arguments=arguments):
                result = execute_tool("wait", arguments, tool_registry)

                self.assertIsNone(result.wait_duration)
                self.assertIn("Wait failed", result.content)

    def test_valid_wait_duration(self) -> None:
        valid_arguments = [('{"seconds": 10}', 10), ('{"seconds": 0.5}', 0.5)]

        for arguments, expected_duration in valid_arguments:
            with self.subTest(arguments=arguments):
                result = execute_tool("wait", arguments, tool_registry)

                self.assertEqual(result.wait_duration, expected_duration)
                self.assertIn("Wait confirmed", result.content)

    def test_empty_registry_does_not_use_default_tools(self) -> None:
        result = execute_tool("get_current_time", "{}", {})

        self.assertIn("does not exist", result.content)
