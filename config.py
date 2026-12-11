import os

from dotenv import load_dotenv
from openai import AsyncOpenAI
from agents import (
    OpenAIChatCompletionsModel,
    set_tracing_disabled
)
from langchain_groq import ChatGroq

# Load environment variables
load_dotenv()

# Retrieve Groq configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-120b"
)

# Validate API key
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing.")

# Disable OpenAI tracing
set_tracing_disabled(True)

# Create Groq-compatible client
groq_client = AsyncOpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)

# Model for OpenAI Agents SDK
agent_model = OpenAIChatCompletionsModel(
    model=GROQ_MODEL,
    openai_client=groq_client
)

# Model for LangChain SQL agents
sql_model = ChatGroq(
    model=GROQ_MODEL,
    api_key=GROQ_API_KEY,
    temperature=0,
    model_kwargs={
       "parallel_tool_calls": False
    }
)

