
import sqlite3

DB_PATH = "../mwi_dataset/database/mwi_enterprise.db"

# Connect to the database
connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

# Get all table names
cursor.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    ORDER BY name;
""")

tables = cursor.fetchall()

print("\n===== DATABASE TABLES =====")

for (table_name,) in tables:
    print(f"\nTable: {table_name}")

    # Get column information
    cursor.execute(f'PRAGMA table_info("{table_name}")')
    columns = cursor.fetchall()

    print("Columns:")
    for column in columns:
        print(f"  {column[1]} ({column[2]})")

    # Get number of records
    cursor.execute(f'SELECT COUNT(*) FROM "{table_name}"')
    count = cursor.fetchone()[0]

    print(f"Total records: {count}")

connection.close()
print("\nDatabase inspection complete!")
