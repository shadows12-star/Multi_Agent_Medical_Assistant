import os

from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

client = TavilyClient(
    api_key=os.getenv("TAVILY_API_KEY")
)

response = client.search(
    query="What is diabetes?",
    search_depth="basic",
    max_results=3,
    include_domains=[
        "who.int",
        "cdc.gov",
        "nih.gov"
    ]
)

for result in response["results"]:
    print("Title:", result["title"])
    print("URL:", result["url"])
    print("Content:", result["content"])
    print("-" * 50)