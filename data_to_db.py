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

# Create a table for file metadata
cursor.execute("""
CREATE TABLE IF NOT EXISTS uploads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_name TEXT,
    file_hash TEXT UNIQUE,
    upload_date TEXT,
    schema_signature TEXT
)
""")
conn.commit()


def hash_file(file_path):
    """Hash the full contents of the CSV file for duplicate detection."""
    with open(file_path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()
    
def process_all_csvs():
    for filename in os.listdir(DATA_FOLDER):
        if filename.endswith(".csv"):
            file_path = os.path.join(DATA_FOLDER, filename)

            # Hash the file
            file_hash = hash_file(file_path)

            # Check for duplicates
            cursor.execute("SELECT * FROM uploads WHERE file_hash = ?", (file_hash,))
            if cursor.fetchone():
                print(f"🔁 Skipping duplicate: {filename}")
                continue

            # Load data
            df = pd.read_csv(file_path)

            # Create schema signature
            schema = ",".join(df.columns.astype(str).tolist())

            # Store metadata in DB
            cursor.execute("""
            INSERT INTO uploads (file_name, file_hash, upload_date, schema_signature)
            VALUES (?, ?, ?, ?)
            """, (filename, file_hash, datetime.now().isoformat(), schema))
            conn.commit()

            print(f"✅ Added: {filename}")
if __name__ == "__main__":
    process_all_csvs()
    conn.close()

