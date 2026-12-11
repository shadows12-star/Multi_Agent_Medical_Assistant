from pathlib import Path

import pandas as pd

from sqlalchemy import create_engine, URL, text


# Project directories
BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"

DB_DIR = BASE_DIR / "databases"

DB_DIR.mkdir(exist_ok=True)


# Reusable database creation function
def create_database(csv_name, db_name, table_name):

    # Load CSV file
    csv_path = DATA_DIR / csv_name

    df = pd.read_csv(csv_path)

    # Database file path
    db_path = DB_DIR / db_name

    # Create SQLAlchemy engine
    engine = create_engine(
        URL.create(
            "sqlite",
            database=str(db_path)
        )
    )

    try:
        # Convert DataFrame into SQL table
        df.to_sql(
            name=table_name,
            con=engine,
            if_exists="replace",
            index=False
        )

        # Verify inserted records
        with engine.connect() as connection:

            count = connection.execute(
                text(f"SELECT COUNT(*) FROM {table_name}")
            ).scalar_one()

        print(f"Database: {db_name}")
        print(f"Table: {table_name}")
        print(f"CSV rows: {len(df)}")
        print(f"Database rows: {count}")
        print("-" * 40)

        assert count == len(df)

    finally:
        engine.dispose()


if __name__ == "__main__":

    create_database(
        "heart.csv",
        "heart_disease.db",
        "heart_disease"
    )

    create_database(
        "cancer.csv",
        "cancer.db",
        "cancer"
    )

    create_database(
        "diabetes.csv",
        "diabetes.db",
        "diabetes"
    )

    print("All databases created successfully!")