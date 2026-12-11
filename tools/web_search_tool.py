import os

from dotenv import load_dotenv

from tavily import TavilyClient

from agents import function_tool


load_dotenv()


@function_tool
def MedicalWebSearchTool(question: str) -> str:
    """
    Search reliable medical websites for general
    medical knowledge.

    Use for disease definitions, symptoms, causes,
    prevention, treatments and general medical facts.

    Do not use for statistics from the local datasets.

    Args:
        question: General medical search question.
    """

    print("\n[TOOL CALLED] MedicalWebSearchTool")

    api_key = os.getenv("TAVILY_API_KEY")

    if not api_key:
        return "Tavily API key is missing."

    client = TavilyClient(api_key=api_key)

    response = client.search(
        query=question,
        search_depth="basic",
        max_results=3,
        include_domains=[
            "who.int",
            "cdc.gov",
            "nih.gov",
            "nhs.uk",
            "cancer.gov"
        ]
    )

    results = response.get("results", [])

    if not results:
        return "No relevant medical sources found."

    formatted_results = []

    for result in results:

        formatted_results.append(
            f"Title: {result['title']}\n"
            f"URL: {result['url']}\n"
            f"Content: {result['content']}\n"
        )

    return "\n".join(formatted_results)