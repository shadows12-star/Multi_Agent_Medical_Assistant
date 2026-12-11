import sqlite3

from pathlib import Path

from sqlalchemy import create_engine

from langchain_community.utilities import SQLDatabase

from langchain_community.agent_toolkits import (
    create_sql_agent
)

from config import sql_model


BASE_DIR = Path(__file__).resolve().parent

DB_DIR = BASE_DIR / "databases"


# Database names and corresponding tables
TABLES = {
    "heart_disease.db": "heart_disease",
    "cancer.db": "cancer",
    "diabetes.db": "diabetes"
}


# Create a read-only SQLite connection
def connect_readonly(db_path):

    connection = sqlite3.connect(
        db_path.as_uri() + "?mode=ro",
        uri=True
    )

    connection.execute("PRAGMA query_only = ON")

    def authorize(action, arg1, arg2, db, source):

        # Prevent access to additional databases
        if action in (
            sqlite3.SQLITE_ATTACH,
            sqlite3.SQLITE_DETACH
        ):
            return sqlite3.SQLITE_DENY

        # Allow only schema-related PRAGMA operations
        if action == sqlite3.SQLITE_PRAGMA:

            allowed = {
                "table_info",
                "table_xinfo",
                "index_list",
                "index_info",
                "index_xinfo",
                "foreign_key_list",
                "database_list",
                "read_uncommitted"
            }

            if (arg1 or "").lower() not in allowed:
                return sqlite3.SQLITE_DENY

        return sqlite3.SQLITE_OK

    connection.set_authorizer(authorize)

    return connection


# Reusable SQL question-answering function
def query_database(db_name, question):

    if db_name not in TABLES:
        raise ValueError("Unknown database.")

    db_path = DB_DIR / db_name

    if not db_path.exists():
        raise FileNotFoundError(
            f"Database not found: {db_path}"
        )

    # Create read-only SQLAlchemy engine
    engine = create_engine(
        "sqlite://",
        creator=lambda: connect_readonly(db_path)
    )

    try:
        # Create LangChain database wrapper
        db = SQLDatabase(
            engine,
            include_tables=[TABLES[db_name]],
            sample_rows_in_table_info=0
        )

        # Create LangChain SQL agent
        agent_executor = create_sql_agent(
            llm=sql_model,
            db=db,
            agent_type="tool-calling",
            verbose=True,
            top_k=10,
            max_iterations=8,
            max_execution_time=120,
            agent_executor_kwargs={
                "return_intermediate_steps": True
            }
        )
        

        # Execute the user's question
        result = agent_executor.invoke({
            "input": (
                f"Question: {question}\n"
                "Use only the connected dataset. "
                "Execute SQL before answering. "
                "Count records, not unique patients. "
                "Explain relevant data limitations. "
                "Do not provide medical diagnoses. "
                "Do not invent unavailable information."
            )
        })

        # Check for successful SQL execution
        successful_queries = []

        for action, observation in result.get(
            "intermediate_steps", []
        ):

            if action.tool == "sql_db_query":

                if not str(observation).startswith("Error:"):

                    successful_queries.append(
                        action.tool_input
                    )

        if not successful_queries:
            return (
                "Unable to verify an answer through "
                "successful SQL execution."
            )

        return (
            f"Dataset: {db_name}\n"
            f"Answer: {result['output']}\n"
            f"Executed SQL: {successful_queries[-1]}"
        )

    finally:
        engine.dispose()