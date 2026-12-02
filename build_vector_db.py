

import json
import chromadb
from sentence_transformers import SentenceTransformer

INPUT_FILE = "chunks.jsonl"
DB_PATH = "./chroma_db"
COLLECTION_NAME = "neuryx_knowledge"

BATCH_SIZE = 256

print("Loading embedding model...")
model = SentenceTransformer("all-MiniLM-L6-v2")

print("Connecting to ChromaDB...")
client = chromadb.PersistentClient(path=DB_PATH)

# Rebuild the collection to avoid retaining old or outdated chunks.
try:
    client.delete_collection(COLLECTION_NAME)
    print("Old collection deleted.")
except Exception:
    print("No old collection found.")

collection = client.create_collection(
    name=COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"}
)


def prepare_metadata(record):
    """Convert metadata into ChromaDB-compatible values."""

    metadata = {
        "source": record["source"],
        "filename": record["filename"],
        "relative_path": record["relative_path"],
        "record_id": record["record_id"],
        "chunk_index": record["chunk_index"]
    }

    if record.get("page_number") is not None:
        metadata["page_number"] = record["page_number"]

    if record.get("line_number") is not None:
        metadata["line_number"] = record["line_number"]

    # Preserve original structured metadata as JSON.
    original_metadata = record.get("metadata", {})

    metadata["record_metadata_json"] = json.dumps(
        original_metadata,
        ensure_ascii=False
    )

    # Add individual metadata fields for filtering.
    for key, value in original_metadata.items():
        if value is None:
            continue

        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)
        elif not isinstance(value, (str, int, float, bool)):
            value = str(value)

        metadata[f"field_{key}"] = value

    return metadata


print("Reading chunks and creating embeddings...")

documents = []
metadatas = []
ids = []

total_stored = 0


def store_batch():
    global total_stored

    if not documents:
        return

    embeddings = model.encode(
        documents,
        normalize_embeddings=True,
        show_progress_bar=False
    ).tolist()

    collection.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings
    )

    total_stored += len(documents)

    print("Chunks stored:", total_stored)

    documents.clear()
    metadatas.clear()
    ids.clear()


with open(INPUT_FILE, "r", encoding="utf-8") as file:

    for line in file:
        record = json.loads(line)

        documents.append(record["text"])
        metadatas.append(prepare_metadata(record))
        ids.append(record["chunk_id"])

        if len(documents) >= BATCH_SIZE:
            store_batch()

# Store the remaining chunks.
store_batch()

print("\n===== VECTOR DATABASE READY =====")
print("Total chunks stored:", collection.count())
print("Database location:", DB_PATH)
print("Collection name:", COLLECTION_NAME)
