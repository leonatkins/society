import asyncio
import logging

from agent import Agent

logger = logging.getLogger(__name__)

agent1 = Agent("Jupiter")
agent2 = Agent("Saturn")

assert agent1.messages is not agent2.messages

agent1.add_user_message("Hello, Jupiter. Introduce yourself!")
agent2.add_user_message("Hi, Saturn. Wait for 10 seconds.")

assert len(agent1.messages) == 2
assert agent2.messages[-1]["role"] == "user"


async def main():
    terminal_handler = logging.StreamHandler()
    terminal_handler.setLevel(logging.INFO)

    file_handler = logging.FileHandler("society.log", encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    terminal_handler.setFormatter(formatter)
    file_handler.setFormatter(formatter)

    logging.basicConfig(
        level=logging.DEBUG,
        handlers=[terminal_handler, file_handler],
    )

    logger.info("Society started")

    await asyncio.gather(
        agent1.run(),
        agent2.run(),
    )


asyncio.run(main())
