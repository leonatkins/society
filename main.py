import asyncio
import logging

from rich.logging import RichHandler

from agent import Agent
from logging_utils import AgentFormatter
from society import Society

logger = logging.getLogger(__name__)

society = Society()

agents = {
    "Jupiter": "#ffad50",
    "Saturn": "#ffff00",
    "Mars": "#ff0000",
    "Neptune": "#31cfff",
}

for name, color in agents.items():
    society.register_agent(Agent(name), color)


async def main():
    terminal_handler = RichHandler(
        show_time=True,
        show_level=True,
        show_path=False,
        log_time_format="%H:%M:%S",
        markup=True,
    )
    terminal_handler.setLevel(logging.INFO)

    file_handler = logging.FileHandler("society.log", encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)

    file_formatter = AgentFormatter(
        colors=None,
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    terminal_handler.setFormatter(
        AgentFormatter(society.agent_colors, "%(name)s: %(message)s")
    )
    file_handler.setFormatter(file_formatter)

    logging.basicConfig(
        level=logging.DEBUG,
        handlers=[terminal_handler, file_handler],
    )

    logging.getLogger("httpx2").setLevel(logging.WARNING)

    logger.info("Society started")

    await society.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Society stopped")
