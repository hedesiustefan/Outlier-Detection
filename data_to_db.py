import sqlite3
import pandas as pd
import hashlib
import os
from datetime import datetime

# Set paths
DATA_FOLDER = "data"
DB_PATH = "db/app_data.db"

# Connect to the SQLite database
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

def hash_file(file_path):
    """Hash the full contents of the CSV file for duplicate detection."""
    with open(file_path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()

def process_all_csvs():
    for filename in os.listdir(DATA_FOLDER):
        if filename.endswith(".csv"):
            file_path = os.path.join(DATA_FOLDER, filename)

            # Hash the file to detect duplicates
            file_hash = hash_file(file_path)

            # Check if a table already exists with the same name (without .csv extension)
            table_name = filename.replace(".csv", "")
            cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table_name}'")
            if cursor.fetchone():
                print(f"🔁 Skipping duplicate table: {table_name}")
                continue

            # Load data from CSV
            df = pd.read_csv(file_path)

            # Create the table with columns matching the CSV headers
            columns = ", ".join([f'"{col}" TEXT' for col in df.columns])  # Treat all columns as TEXT for simplicity
            cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS "{table_name}" (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                {columns}
            )
            """)
            conn.commit()

            # Insert data into the newly created table
            for _, row in df.iterrows():
                values = tuple(row)
                placeholders = ", ".join("?" for _ in range(len(values)))
                cursor.execute(f"""
                INSERT INTO "{table_name}" ({', '.join(df.columns)}) 
                VALUES ({placeholders})
                """, values)
            conn.commit()

            print(f"✅ Added data from: {filename}")

if __name__ == "__main__":
    process_all_csvs()
    conn.close()
