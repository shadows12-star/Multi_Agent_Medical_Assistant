from agents import function_tool

from sql_agent import query_database


@function_tool
def HeartDiseaseDBTool(question: str) -> str:
    """
    Answer statistical and data-specific questions
    about the heart disease dataset.

    Use for record counts, age, cholesterol,
    blood pressure, heart rate, heart disease
    classifications and dataset comparisons.

    Args:
        question: Question about the heart disease dataset.
    """

    print("\n[TOOL CALLED] HeartDiseaseDBTool")

    return query_database(
        "heart_disease.db",
        question
    )