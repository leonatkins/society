import asyncio
import logging

from rich.logging import RichHandler

from agent import Agent
from logging_utils import AgentFormatter

logger = logging.getLogger(__name__)

agent1 = Agent("Jupiter")
agent2 = Agent("Saturn")

assert agent1.messages is not agent2.messages

agent1.add_user_message("Hello, Jupiter. Introduce yourself!")
agent2.add_user_message("Hi, Saturn. Wait for 10 seconds.")

assert len(agent1.messages) == 2
assert agent2.messages[-1]["role"] == "user"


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

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    terminal_handler.setFormatter(AgentFormatter("%(name)s: %(message)s"))
    file_handler.setFormatter(formatter)

    logging.basicConfig(
        level=logging.DEBUG,
        handlers=[terminal_handler, file_handler],
    )

    logging.getLogger("httpx2").setLevel(logging.WARNING)

    logger.info("Society started")

    await asyncio.gather(
        agent1.run(),
        agent2.run(),
    )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Society stopped")
