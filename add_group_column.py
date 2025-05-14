import sqlite3
import os

def add_group_column(db_path):
    """Add a Group column with default value 0 to all tables in the database."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get all table names
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
    tables = cursor.fetchall()
    
    for table in tables:
        table_name = table[0]
        try:
            # Add Group column with default value 0
            cursor.execute(f"ALTER TABLE `{table_name}` ADD COLUMN `Group` INTEGER DEFAULT 0;")
            print(f"✅ Added Group column to table: {table_name}")
        except sqlite3.OperationalError as e:
            if "duplicate column name" in str(e):
                print(f"ℹ️ Group column already exists in table: {table_name}")
            else:
                print(f"❌ Error adding Group column to table {table_name}: {e}")
    
    conn.commit()
    conn.close()

def main():
    # Process both databases
    databases = ["db/prod_data.db", "db/demo_data.db"]
    
    for db_path in databases:
        if os.path.exists(db_path):
            print(f"\nProcessing database: {db_path}")
            add_group_column(db_path)
        else:
            print(f"❌ Database not found: {db_path}")

if __name__ == "__main__":
    main() 