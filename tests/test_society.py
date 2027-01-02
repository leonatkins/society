import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from agent import Agent
from society import Society


class TestSociety(unittest.TestCase):
    def test_agent_registration(self) -> None:
        society = Society()
        agent = Agent("Jupiter")

        society.register_agent(agent, "cyan")

        self.assertIs(society.agents["Jupiter"], agent)
        self.assertEqual(society.agent_colors["Jupiter"], "cyan")

    def test_duplicate_registration(self) -> None:
        society = Society()
        original = Agent("Jupiter")
        society.register_agent(original, "cyan")

        with self.assertRaises(ValueError):
            society.register_agent(Agent("Jupiter"), "red")

        self.assertIs(society.agents["Jupiter"], original)
        self.assertEqual(society.agent_colors["Jupiter"], "cyan")

    def test_agent_discovery(self) -> None:
        society = Society()
        self.assertEqual(society.get_agent_names(), [])

        society.register_agent(Agent("Jupiter"), "cyan")
        society.register_agent(Agent("Saturn"), "yellow")
        society.register_agent(Agent("Mars"), "red")
        society.register_agent(Agent("Neptune"), "green")

        self.assertCountEqual(
            society.get_agent_names(), ["Jupiter", "Saturn", "Mars", "Neptune"]
        )


class TestSocietyExecution(unittest.IsolatedAsyncioTestCase):
    async def test_agents_receive_roster_before_execution(self) -> None:
        society = Society()
        jupiter = Agent("Jupiter")
        saturn = Agent("Saturn")
        society.register_agent(jupiter, "cyan")
        society.register_agent(saturn, "yellow")

        async def verify_roster() -> None:
            self.assertEqual(jupiter.known_agents, ["Saturn"])
            self.assertEqual(saturn.known_agents, ["Jupiter"])

        with (
            patch.object(jupiter, "run", AsyncMock(side_effect=verify_roster)),
            patch.object(saturn, "run", AsyncMock(side_effect=verify_roster)),
        ):
            await society.run()

    async def test_concurrent_execution(self) -> None:
        society = Society()
        jupiter = Agent("Jupiter")
        saturn = Agent("Saturn")
        society.register_agent(jupiter, "cyan")
        society.register_agent(saturn, "yellow")

        jupiter_started = asyncio.Event()
        saturn_started = asyncio.Event()

        async def run_jupiter() -> None:
            jupiter_started.set()
            await saturn_started.wait()

        async def run_saturn() -> None:
            saturn_started.set()
            await jupiter_started.wait()

        mock_jupiter = AsyncMock(side_effect=run_jupiter)
        mock_saturn = AsyncMock(side_effect=run_saturn)

        with (
            patch.object(jupiter, "run", mock_jupiter),
            patch.object(saturn, "run", mock_saturn),
        ):
            await asyncio.wait_for(society.run(), timeout=2)

        mock_jupiter.assert_awaited_once_with()
        mock_saturn.assert_awaited_once_with()
