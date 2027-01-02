import asyncio

from agent import Agent


class Society:
    def __init__(self) -> None:
        self.agents: dict[str, Agent] = {}
        self.agent_colors: dict[str, str] = {}

    def register_agent(self, agent: Agent, color: str) -> None:
        name = agent.name

        if name in self.agents:
            raise ValueError("Agent with that name already exists")

        self.agents[name] = agent
        self.agent_colors[name] = color

    def get_agent_names(self) -> list[str]:
        return list(self.agents.keys())

    async def run(self) -> None:
        names = self.get_agent_names()

        for agent in self.agents.values():
            agent.set_known_agents(names)

        await asyncio.gather(*(agent.run() for agent in self.agents.values()))
