from agents import Agent, Runner, function_tool, ModelSettings
from config import agent_model


@function_tool
def add_numbers(a: int, b: int) -> int:
    """Add two integer numbers together."""

    print(f"Tool executed: {a} + {b}")

    return a + b


agent = Agent(
    name="CalculatorAgent",
    instructions=(
        "You are a calculator assistant. "
        "Always use the provided tool for addition."
    ),
    model=agent_model,
    model_settings=ModelSettings(
        parallel_tool_calls=False
    ),
    tools=[add_numbers]
)

result = Runner.run_sync(
    agent,
    "What is 25 plus 45?"
)

print("Final answer:", result.final_output)