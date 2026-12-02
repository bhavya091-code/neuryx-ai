
import sqlite3
from pprint import pprint

DB_PATH = "../mwi_dataset/database/mwi_enterprise.db"

connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

tables = [
    "creators",
    "payouts",
    "employees",
    "fraud_overrides",
    "transactions"
]

for table in tables:
    print("\n" + "=" * 60)
    print(f"TABLE: {table.upper()}")
    print("=" * 60)

    cursor.execute(f'SELECT * FROM "{table}" LIMIT 3')

    columns = [description[0] for description in cursor.description]

    print("Columns:", columns)

    for row in cursor.fetchall():
        pprint(dict(zip(columns, row)))

connection.close()
