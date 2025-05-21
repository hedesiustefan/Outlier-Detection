import sqlite3
import pandas as pd
import hashlib
import os
import sys
from datetime import datetime


def get_paths(env):
    """Return data folder and db path based on environment."""
    if env == "prod":
        data_folder = "prod_data"
        db_path = "db/prod_data.db"
    elif env == "demo":
        data_folder = "demo_data"
        db_path = "db/demo_data.db"
    else:
        raise ValueError("Environment must be 'prod' or 'demo'")
    return data_folder, db_path


def hash_file(file_path):
    """Hash the full contents of the CSV file for duplicate detection."""
    with open(file_path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def process_all_csvs(data_folder, db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    for filename in os.listdir(data_folder):
        if filename.endswith(".csv"):
            file_path = os.path.join(data_folder, filename)

            # Hash the file to detect duplicates
            file_hash = hash_file(file_path)

            # Check if a table already exists with the same name (without .csv extension)
            table_name = filename.replace(".csv", "")
            cursor.execute(
                f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table_name}'"
            )
            if cursor.fetchone():
                print(f"🔁 Skipping duplicate table: {table_name}")
                continue

            # Load data from CSV
            df = pd.read_csv(file_path)

            # Create the table with columns matching the CSV headers
            columns = ", ".join(
                [f'"{col}" TEXT' for col in df.columns]
            )  # Treat all columns as TEXT for simplicity
            cursor.execute(
                f"""
            CREATE TABLE IF NOT EXISTS "{table_name}" (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                {columns}
            )
            """
            )
            conn.commit()

            # Insert data into the newly created table
            for _, row in df.iterrows():
                values = tuple(row)
                placeholders = ", ".join("?" for _ in range(len(values)))
                cursor.execute(
                    f"""
                INSERT INTO "{table_name}" ({', '.join(df.columns)}) 
                VALUES ({placeholders})
                """,
                    values,
                )
            conn.commit()

            print(f"✅ Added data from: {filename}")
    conn.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python data_to_db.py [prod|demo]")
        sys.exit(1)
    env = sys.argv[1]
    data_folder, db_path = get_paths(env)
    process_all_csvs(data_folder, db_path)
