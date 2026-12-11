from agents import function_tool

from sql_agent import query_database


@function_tool
def DiabetesDBTool(question: str) -> str:
    """
    Answer statistical and data-specific questions
    about the diabetes dataset.

    Use for record counts, glucose, insulin,
    BMI, age, blood pressure, pregnancy counts
    and diabetes outcome classifications.

    Args:
        question: Question about the diabetes dataset.
    """

    print("\n[TOOL CALLED] DiabetesDBTool")

    return query_database(
        "diabetes.db",
        question
    )