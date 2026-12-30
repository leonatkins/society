import asyncio

from agent import Agent

agent1 = Agent("Jupiter")
agent2 = Agent("Saturn")

assert agent1.messages is not agent2.messages

agent1.add_user_message("Hello, Jupiter. Can you tell me what 400 + 13 is?")
agent2.add_user_message("Hi, Saturn. What's the time?")

assert len(agent1.messages) == 2
assert agent2.messages[-1]["role"] == "user"


async def main():
    await asyncio.gather(
        agent1.run_inference_loop(),
        agent2.run_inference_loop(),
    )


asyncio.run(main())
