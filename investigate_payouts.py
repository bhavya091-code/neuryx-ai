
import sqlite3

DB_PATH = "../mwi_dataset/database/mwi_enterprise.db"

connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

query = """
SELECT
    creators.creator_id,
    creators.handle,
    creators.kyc_status,
    payouts.payout_id,
    payouts.gross_inr,
    payouts.net_inr,
    payouts.status,
    payouts.paid_at,
    employees.name AS approver_name,
    employees.role AS approver_role

FROM creators

JOIN payouts
    ON creators.creator_id = payouts.creator_id

LEFT JOIN employees
    ON payouts.approved_by = employees.emp_id

ORDER BY payouts.gross_inr DESC;
"""

cursor.execute(query)

rows = cursor.fetchall()

print("\n===== LARGEST CREATOR PAYOUTS =====")

for row in rows:
    print(row)

connection.close()
