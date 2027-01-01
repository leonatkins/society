import unittest

from tools import ToolResult, execute_tool


class TestTools(unittest.TestCase):
    def test_valid_tool(self) -> None:
        tool_result = execute_tool("get_current_time", "{}")

        self.assertIsInstance(tool_result, ToolResult)
        self.assertIsNone(tool_result.wait_duration)

    def test_malformed_json(self) -> None:
        tool_result = execute_tool("get_current_time", "{")

        self.assertIn("JSONDecodeError", tool_result.content)

    def test_invalid_dictionary_arguments(self) -> None:
        tool_result = execute_tool("get_current_time", "[]")

        self.assertIn("not a dictionary", tool_result.content)

    def test_unknown_tool(self) -> None:
        tool_result = execute_tool("eat_chocolate", "{}")

        self.assertIn("does not exist", tool_result.content)

    def test_unexpected_argument(self) -> None:
        tool_result = execute_tool("get_current_time", '{"x": 1}')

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
                result = execute_tool("wait", arguments)

                self.assertIsNone(result.wait_duration)
                self.assertIn("Wait failed", result.content)

    def test_valid_wait_duration(self) -> None:
        valid_arguments = [('{"seconds": 10}', 10), ('{"seconds": 0.5}', 0.5)]

        for arguments, expected_duration in valid_arguments:
            with self.subTest(arguments=arguments):
                result = execute_tool("wait", arguments)

                self.assertEqual(result.wait_duration, expected_duration)
                self.assertIn("Wait confirmed", result.content)
