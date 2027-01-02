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

        if any(
            tool in agent.tool_registry for tool in ("send_message", "broadcast_message")
        ):
            raise ValueError("Agent already has a messaging tool")

        agent.register_function_tool(
            name="send_message",
            description="Send a message to one or more distinct other agents using their names",
            function=partial(self.send_message_tool, agent.name),
        )
        agent.register_function_tool(
            name="broadcast_message",
            description="Send a message to every other registered agent",
            function=partial(self.broadcast_message_tool, agent.name),
        )

        self.agents[name] = agent
        self.agent_colors[name] = color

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
        recipients: Annotated[list[str], "Names of the receiving agents"],
        content: Annotated[str, "Content of the message"],
    ) -> str:
        try:
            self.send_message(sender, recipients, content)
        except ValueError as error:
            return f"Message failed: {error}"

        return f"Message delivered to {', '.join(recipients)}"

    def broadcast_message_tool(
        self,
        sender: str,
        content: Annotated[str, "Content of the message"],
    ) -> str:
        try:
            recipients = self.broadcast_message(sender, content)
        except ValueError as error:
            return f"Message failed: {error}"

        return f"Message broadcast to {', '.join(recipients)}"

    def send_message(
        self,
        sender: str,
        recipients: list[str],
        content: str,
    ) -> None:
        self.deliver_message(sender, recipients, content, is_broadcast=False)

    def broadcast_message(self, sender: str, content: str) -> tuple[str, ...]:
        recipients = [name for name in self.agents if name != sender]
        self.deliver_message(sender, recipients, content, is_broadcast=True)
        return tuple(recipients)

    def deliver_message(
        self, sender: str, recipients: list[str], content: str, *, is_broadcast: bool
    ) -> None:
        if sender not in self.agents:
            raise ValueError("Invalid sender or recipient")

        if not isinstance(recipients, list) or not all(
            isinstance(name, str) for name in recipients
        ):
            raise ValueError("Recipients must be a list of strings")
        if not recipients:
            raise ValueError("At least one recipient is required")
        if len(set(recipients)) != len(recipients):
            raise ValueError("Duplicate recipients are not allowed")
        if sender in recipients:
            raise ValueError("Cannot send a message to yourself")
        if any(name not in self.agents for name in recipients):
            raise ValueError("Invalid sender or recipient")
        if not isinstance(content, str):
            raise ValueError("content must be a string")
        if not content.strip():
            raise ValueError("Content cannot be empty or whitespace")

        message = AgentMessage(
            sender=sender,
            recipients=tuple(recipients),
            content=content,
            is_broadcast=is_broadcast,
        )

        for recipient in message.recipients:
            self.agents[recipient].inbox.put_nowait(message)

        self.agents[sender].logger.info(
            "%s",
            content,
            extra={"recipients": message.recipients, "is_broadcast": is_broadcast},
        )
