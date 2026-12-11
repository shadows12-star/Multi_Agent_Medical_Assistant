import os
import sqlite3
import pandas as pd
import sqlalchemy

from dotenv import load_dotenv
from openai import AsyncOpenAI
from agents import Agent, Runner, function_tool
from langchain_classic.agents import AgentExecutor
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import create_sql_agent
from langchain_groq import ChatGroq
from tavily import TavilyClient

load_dotenv()

print("All required libraries imported successfully.")
print("Pandas version:", pd.__version__)
print("SQLite version:", sqlite3.sqlite_version)
print("SQLAlchemy version:", sqlalchemy.__version__)

if os.getenv("GROQ_API_KEY"):
    print("Groq API key: Found")
else:
    print("Groq API key: Missing")

if os.getenv("TAVILY_API_KEY"):
    print("Tavily API key: Found")
else:
    print("Tavily API key: Missing")

print("Selected model:", os.getenv("GROQ_MODEL"))

print("Environment check completed.")