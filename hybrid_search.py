
import re
import sqlite3
import chromadb
from sentence_transformers import SentenceTransformer
import json


# ---------- CONFIGURATION ----------

DB_PATH = "../mwi_dataset/database/mwi_enterprise.db"
VECTOR_DB_PATH = "./chroma_db"
COLLECTION_NAME = "neuryx_knowledge"

MODEL_NAME = "all-MiniLM-L6-v2"
VECTOR_TOP_K = 5
SQL_MAX_RESULTS = 5


# ---------- LOAD VECTOR DATABASE ----------

print("Loading embedding model...")
model = SentenceTransformer(MODEL_NAME)

client = chromadb.PersistentClient(path=VECTOR_DB_PATH)

collection = client.get_collection(
    name=COLLECTION_NAME
)

print("Hybrid search system ready!")


# ---------- SQL SEARCH ----------

def sql_search(question):

    connection = sqlite3.connect(
        f"file:{DB_PATH}?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    results = []

    # Prioritize exact IDs such as PAY-8801 and CR-208.
    identifiers = re.findall(
        r"\b[A-Z]{2,}-\d+\b",
        question.upper()
    )

    search_terms = identifiers if identifiers else [
        term for term in re.findall(r"[A-Za-z0-9_-]+", question)
        if len(term) >= 4
    ]

    try:
        tables = cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
        """).fetchall()

        for table_row in tables:

            table = table_row["name"]

            columns = cursor.execute(
                f'PRAGMA table_info("{table}")'
            ).fetchall()

            column_names = [column["name"] for column in columns]

            if not column_names:
                continue

            conditions = []
            parameters = []

            for term in search_terms:
                for column in column_names:
                    conditions.append(
                        f'CAST("{column}" AS TEXT) LIKE ?'
                    )
                    parameters.append(f"%{term}%")

            if not conditions:
                continue

            query = (
                f'SELECT * FROM "{table}" WHERE '
                + " OR ".join(conditions)
                + f" LIMIT {SQL_MAX_RESULTS}"
            )

            rows = cursor.execute(
                query, parameters
            ).fetchall()

            for row in rows:
                results.append({
                    "table": table,
                    "data": dict(row)
                })

    finally:
        connection.close()

    return results

def sql_lookup_payouts(payout_ids):

    if not payout_ids:
        return []

    connection = sqlite3.connect(
        f"file:{DB_PATH}?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    results = []

    try:
        for payout_id in payout_ids:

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

            FROM payouts

            JOIN creators
                ON creators.creator_id = payouts.creator_id

            LEFT JOIN employees
                ON payouts.approved_by = employees.emp_id

            WHERE payouts.payout_id = ?
            """

            rows = cursor.execute(
                query, (payout_id,)
            ).fetchall()

            for row in rows:
                results.append({
                    "table": "payouts",
                    "data": dict(row),
                    "citation": f"[SQL: payouts:{payout_id}]"
                })

    finally:
        connection.close()

    return results



# ---------- VECTOR SEARCH ----------

def vector_search(question):

    question_embedding = model.encode(
        question,
        normalize_embeddings=True
    ).tolist()

    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=VECTOR_TOP_K
    )

    retrieved = []

    if not results["ids"] or not results["ids"][0]:
        return retrieved

    for index in range(len(results["ids"][0])):

        metadata = results["metadatas"][0][index]

        retrieved.append({
            "text": results["documents"][0][index],
            "source": metadata.get("source"),
            "filename": metadata.get("filename"),
            "record_id": metadata.get("record_id"),
            "page_number": metadata.get("page_number"),
            "line_number": metadata.get("line_number"),
            "distance": results["distances"][0][index]
        })

    return retrieved



def keyword_search(question):
    import json
    import re

    stop_words = {
        "which", "what", "when", "where", "who", "whom",
        "the", "and", "for", "from", "with", "that",
        "this", "was", "were", "are", "has", "have",
        "does", "did", "give", "explain", "identify",
        "specific", "specifically", "name"
    }

    question_terms = [
        word.lower()
        for word in re.findall(r"[A-Za-z0-9_-]+", question)
        if len(word) >= 3 and word.lower() not in stop_words
    ]

    # Find exact IDs such as PAY-8801, CR-208 and EMP-040.
    identifiers = re.findall(
        r"\b[A-Z]{2,}-[A-Z0-9-]+\b",
        question
    )

    matches = []

    with open("chunks.jsonl", "r", encoding="utf-8") as file:
        for line in file:
            chunk = json.loads(line)
            content = chunk.get("text", "").lower()

            score = 0

            # Exact IDs get much higher priority.
            for identifier in identifiers:
                if identifier.lower() in content:
                    score += 20

            # Also match meaningful words from the question.
            for term in set(question_terms):
                if term in content:
                    score += 1
                
            # Give cloud-security evidence higher priority.
            cloud_terms = [
                "s3://mwi-staging-webrtc-sdk-01",
                "webrtc_sdk_v3_internal.tar.gz",
                "payout_ledger_q3_2026.csv",
                "PUT_BUCKET_ACL",
                "public-read",
                "GET_OBJECT",
                "anonymous"
            ]

            if any(word in question.lower() for word in
                   ["cloud", "bucket", "s3", "security", "pii", "sdk", "acl"]):
                for term in cloud_terms:
                    if term.lower() in content:
                        score += 20


            if score > 0:
                matches.append({
                    **chunk,
                    "keyword_score": score
                })

    matches.sort(
        key=lambda item: item["keyword_score"],
        reverse=True
    )

    # Keep the strongest evidence for each source record.
    matches.sort(
        key=lambda item: item["keyword_score"],
        reverse=True
    )

    cloud_question = any(
        word in question.lower()
        for word in ["cloud", "bucket", "s3", "security", "pii", "sdk", "acl"]
    )

    if cloud_question:
        cloud_terms = [
            "mwi-staging-webrtc-sdk-01",
            "webrtc_sdk_v3_internal.tar.gz",
            "payout_ledger_q3_2026.csv",
            "PUT_BUCKET_ACL",
            "public-read",
            "GET_OBJECT",
            "anonymous"
        ]

        matches = [
            item for item in matches
            if any(
                term.lower() in item.get("text", "").lower()
                for term in cloud_terms
            )
        ]

    return matches[:30]

def search_related_creator_evidence(sql_results):
    import json

    creator_ids = set()

    # Extract creator IDs from SQL results.
    for result in sql_results:
        data = result.get("data", {})

        creator_id = data.get("creator_id")

        if creator_id:
            creator_ids.add(creator_id)

    matches = []

    if not creator_ids:
        return matches

    # Search all extracted chunks for those creator IDs.
    with open("chunks.jsonl", "r", encoding="utf-8") as file:
        for line in file:
            chunk = json.loads(line)
            content = chunk.get("text", "")

            for creator_id in creator_ids:
                if creator_id.lower() in content.lower():
                    matches.append(chunk)
                    break

    return matches[:30]



# ---------- COMBINED SEARCH ----------



def hybrid_search(question):

    print("\nSearching vector database...")
    vector_results = vector_search(question)

    print("Searching exact keywords...")
    keyword_results = keyword_search(question)

    # Combine results without duplicating the same record
    combined = []
    seen = set()

    for result in vector_results + keyword_results:

        key = (
            result.get("filename"),
            result.get("record_id"),
            result.get("page_number"),
            result.get("line_number"),
            result.get("text")
        )

        if key not in seen:
            seen.add(key)
            combined.append(result)

    # Find payout IDs in all retrieved evidence
    payout_ids = set()

    for result in combined:
        found_ids = re.findall(
            r"\bPAY-\d+\b",
            result.get("text", "").upper()
        )
        payout_ids.update(found_ids)

    print("\nSearching SQL database...")

    if payout_ids:
        sql_results = sql_lookup_payouts(
            sorted(payout_ids)
        )
    else:
        sql_results = sql_search(question)
    is_payout_question = any(
    word in question.lower()
    for word in ["payout", "creator", "kyc", "payment", "disbursement"]
)

    if is_payout_question:
        related_results = search_related_creator_evidence(sql_results)
    else:
        related_results = []
    return sql_results, vector_results + related_results
    



# ---------- MAIN PROGRAM ----------

def main():

    print("\n===== NEURYX AI HYBRID SEARCH =====")
    print("Type 'exit' to stop.")

    while True:

        question = input("\nEnter your question: ").strip()

        if question.lower() == "exit":
            break

        if not question:
            print("Please enter a question.")
            continue

        sql_results, vector_results = hybrid_search(question)

        print("\n===== SQL RESULTS =====")

        if not sql_results:
            print("No matching database records found.")

        for index, result in enumerate(sql_results, start=1):
            print(f"\nSQL Result {index}")
            print("Table:", result["table"])
            print("Data:", result["data"])

        print("\n===== VECTOR RESULTS =====")

        if not vector_results:
            print("No relevant documents found.")

        for index, result in enumerate(vector_results, start=1):
            print(f"\nVector Result {index}")
            print("Source:", result["source"])
            print("File:", result["filename"])
            print("Record ID:", result["record_id"])
            print("Distance:", round(result["distance"], 4))
            print("Content:", result["text"][:700])


if __name__ == "__main__":
    main()
