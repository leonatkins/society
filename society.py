import asyncio
from functools import partial
from typing import Annotated

from agent import Agent
from messages import AgentMessage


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

        agent.register_function_tool(
            name="send_message",
            description="Send a message to another agent",
            function=partial(self.send_message_tool, agent.name),
        )

    def get_agent_names(self) -> list[str]:
        return list(self.agents.keys())

    async def run(self) -> None:
        names = self.get_agent_names()

        for agent in self.agents.values():
            agent.set_known_agents(names)
            agent.add_user_message("The simulation has started")

        await asyncio.gather(*(agent.run() for agent in self.agents.values()))

    def send_message_tool(
        self,
        sender: str,
        recipient: Annotated[str, "Name of the receiving agent"],
        content: Annotated[str, "Content of the message"],
    ) -> str:
        if not isinstance(recipient, str):
            return "Message failed: recipient must be a string"

        if not isinstance(content, str):
            return "Message failed: content must be a string"

        try:
            self.send_message(sender, recipient, content)
        except ValueError as error:
            return f"Message failed: {error}"

        return f"Message delivered to {recipient}"

    def send_message(
        self,
        sender: str,
        recipient: str,
        content: str,
    ) -> None:
        if sender not in self.agents or recipient not in self.agents:
            raise ValueError("Invalid sender or recipient")

        if not content.strip():
            raise ValueError("Content cannot be empty or whitespace")

        message = AgentMessage(
            sender=sender, recipient=recipient, content=content
        )

        self.agents[recipient].inbox.put_nowait(message)

        self.agents[sender].logger.info(
            "%s", content, extra={"recipient": recipient}
        )
