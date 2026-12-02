import re
import json
import sqlite3
from pathlib import Path
import chromadb
from sentence_transformers import SentenceTransformer

# ---------- CONFIGURATION ----------

DATASET_DIR = Path("../mwi_dataset")
VECTOR_DB_PATH = "./chroma_db"
CHUNKS_FILE = "chunks.jsonl"
COLLECTION_NAME = "neuryx_knowledge"

MODEL_NAME = "all-MiniLM-L6-v2"
VECTOR_TOP_K = 8
KEYWORD_TOP_K = 20
SQL_MAX_RESULTS = 15

ID_PATTERN = re.compile(r"\b[A-Z]{2,}-\d+\b")

# ---------- LOAD VECTOR DATABASE ----------

print("Loading embedding model...")
model = SentenceTransformer(MODEL_NAME)

client = chromadb.PersistentClient(path=VECTOR_DB_PATH)
collection = client.get_collection(name=COLLECTION_NAME)

print("Hybrid search system ready!")


def find_sqlite_db(dataset_dir=DATASET_DIR):
    """Automatically locate any SQLite database inside the dataset folder."""
    if not dataset_dir.exists():
        return None
    for pattern in ("*.db", "*.sqlite", "*.sqlite3"):
        matches = list(dataset_dir.rglob(pattern))
        if matches:
            return matches[0]
    return None


def extract_entity_ids(texts):
    """Extract structured IDs like CR-208, PAY-8801, EMP-040, INC-102, etc."""
    ids = set()
    for text in texts:
        if text:
            ids.update(ID_PATTERN.findall(str(text).upper()))
    return ids


# ---------- SQL SEARCH ----------

def sql_search_by_terms(search_terms, db_path=None, exact_ids=False):
    """Search every table and column in any SQLite database dynamically."""
    db_file = db_path or find_sqlite_db()
    if not db_file or not Path(db_file).exists() or not search_terms:
        return []

    connection = sqlite3.connect(f"file:{db_file}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    results = []
    seen_rows = set()

    try:
        tables = cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
        """).fetchall()

        for table_row in tables:
            table = table_row["name"]
            columns = cursor.execute(f'PRAGMA table_info("{table}")').fetchall()
            column_names = [col["name"] for col in columns]
            pk_cols = [col["name"] for col in columns if col["pk"] > 0]
            pk_col = pk_cols[0] if pk_cols else (column_names[0] if column_names else None)

            if not column_names:
                continue

            conditions = []
            parameters = []

            for term in search_terms:
                for column in column_names:
                    if exact_ids:
                        conditions.append(f'UPPER(CAST("{column}" AS TEXT)) = ?')
                        parameters.append(term.upper())
                    else:
                        conditions.append(f'CAST("{column}" AS TEXT) LIKE ?')
                        parameters.append(f"%{term}%")

            if not conditions:
                continue

            query = (
                f'SELECT * FROM "{table}" WHERE '
                + " OR ".join(conditions)
                + f" LIMIT {SQL_MAX_RESULTS}"
            )

            rows = cursor.execute(query, parameters).fetchall()

            for row in rows:
                row_dict = dict(row)
                pk_val = row_dict.get(pk_col, "") if pk_col else ""
                row_sig = (table, json.dumps(row_dict, sort_keys=True, default=str))
                if row_sig not in seen_rows:
                    seen_rows.add(row_sig)
                    results.append({
                        "table": table,
                        "primary_key": pk_val,
                        "citation": f"[SQL: {table}:{pk_val}]" if pk_val != "" else f"[SQL: {table}]",
                        "data": row_dict
                    })
    finally:
        connection.close()

    return results


# ---------- VECTOR SEARCH ----------

def vector_search(question, top_k=VECTOR_TOP_K):
    question_embedding = model.encode(
        question,
        normalize_embeddings=True
    ).tolist()

    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=top_k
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


# ---------- KEYWORD & ENTITY CHUNK SEARCH ----------

def keyword_search(question, extra_ids=None, top_k=KEYWORD_TOP_K):
    stop_words = {
        "which", "what", "when", "where", "who", "whom", "whose",
        "the", "and", "for", "from", "with", "that", "this",
        "was", "were", "are", "has", "have", "had", "does", "did",
        "give", "explain", "identify", "specific", "specifically",
        "name", "show", "tell", "about", "into", "their", "there"
    }

    question_terms = [
        word.lower()
        for word in re.findall(r"[A-Za-z0-9_./:-]+", question)
        if len(word) >= 3 and word.lower() not in stop_words
    ]

    identifiers = extract_entity_ids([question])
    if extra_ids:
        identifiers.update(extra_ids)

    if not Path(CHUNKS_FILE).exists():
        return []

    matches = []
    with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
        for line in file:
            chunk = json.loads(line)
            content = chunk.get("text", "")
            content_lower = content.lower()
            score = 0

            # Exact structured IDs (e.g., CR-208, PAY-8801, EMP-040) get high priority
            for identifier in identifiers:
                if identifier.lower() in content_lower:
                    score += 25

            # Technical/file/URI tokens (e.g., s3://..., .tar.gz, .csv, ACL actions)
            for term in set(question_terms):
                if term in content_lower:
                    score += 5 if any(c in term for c in ("_", "-", "/", ".")) else 2

            if score > 0:
                matches.append({
                    **chunk,
                    "keyword_score": score
                })

    matches.sort(key=lambda item: item["keyword_score"], reverse=True)
    return matches[:top_k]


# ---------- COMBINED TWO-HOP HYBRID SEARCH ----------

def hybrid_search(question):
    # Hop 1: Semantic vector search + initial keyword search
    vector_results = vector_search(question)
    keyword_results = keyword_search(question)

    question_ids = extract_entity_ids([question])
    if question_ids:
        sql_results = sql_search_by_terms(sorted(question_ids), exact_ids=True)
    else:
        terms = [
            t for t in re.findall(r"[A-Za-z0-9_-]+", question)
            if len(t) >= 4
        ]
        sql_results = sql_search_by_terms(terms[:8], exact_ids=False)

    # Hop 2: Discover connected entity IDs across initial documents and SQL rows
    discovered_ids = set(question_ids)
    for item in vector_results[:5] + keyword_results[:8]:
        discovered_ids.update(extract_entity_ids([item.get("text", "")]))
    for row in sql_results:
        discovered_ids.update(extract_entity_ids(row.get("data", {}).values()))

    # Expand SQL and chunk evidence using all discovered entity IDs
    if discovered_ids:
        extra_sql = sql_search_by_terms(sorted(discovered_ids), exact_ids=True)
        seen_sql = {(r["table"], str(r["data"])) for r in sql_results}
        for r in extra_sql:
            sig = (r["table"], str(r["data"]))
            if sig not in seen_sql:
                seen_sql.add(sig)
                sql_results.append(r)

        hop2_chunks = keyword_search(question, extra_ids=discovered_ids, top_k=KEYWORD_TOP_K)
    else:
        hop2_chunks = keyword_results

    # Deduplicate and combine all document/log/email/Slack evidence
    combined_docs = []
    seen_docs = set()

    for result in vector_results + hop2_chunks:
        key = (
            result.get("filename"),
            result.get("record_id"),
            result.get("page_number"),
            result.get("line_number"),
            result.get("text")
        )
        if key not in seen_docs:
            seen_docs.add(key)
            combined_docs.append(result)

    return sql_results, combined_docs[:25]