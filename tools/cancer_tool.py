from agents import function_tool

from sql_agent import query_database


@function_tool
def CancerDBTool(question: str) -> str:
    """
    Answer statistical and data-specific questions
    about the cancer prediction dataset.

    Use for record counts, age, BMI, smoking,
    genetic risk, physical activity, cancer history
    and cancer diagnosis classifications.

    Args:
        question: Question about the cancer dataset.
    """

    print("\n[TOOL CALLED] CancerDBTool")

    return query_database(
        "cancer.db",
        question
    )