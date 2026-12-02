
import sqlite3

DB_PATH = "../mwi_dataset/database/mwi_enterprise.db"


def get_connection():
    connection = sqlite3.connect(
        f"file:{DB_PATH}?mode=ro",
        uri=True
    )
    connection.row_factory = sqlite3.Row
    return connection


def get_database_schema():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        ORDER BY name;
    """)

    tables = cursor.fetchall()

    schema = {}

    for table in tables:
        table_name = table["name"]

        cursor.execute(
            f'PRAGMA table_info("{table_name}")'
        )

        columns = cursor.fetchall()

        schema[table_name] = [
            column["name"] for column in columns
        ]

    connection.close()

    return schema


def search_database(sql, parameters=()):

    if not sql.strip().lower().startswith("select"):
        raise ValueError("Only SELECT queries are allowed.")

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute(sql, parameters)

        results = [dict(row) for row in cursor.fetchall()]

        return results

    finally:
        connection.close()


if __name__ == "__main__":

    print("\n===== DATABASE SCHEMA =====")

    schema = get_database_schema()

    for table, columns in schema.items():
        print(f"\nTable: {table}")
        print("Columns:", ", ".join(columns))

    print("\n===== SAMPLE PAYOUT SEARCH =====")

    results = search_database("""
        SELECT
            payout_id,
            creator_id,
            gross_inr,
            net_inr,
            status,
            paid_at,
            approved_by
        FROM payouts
        ORDER BY gross_inr DESC
        LIMIT 5;
    """)

    for result in results:
        print(result)
