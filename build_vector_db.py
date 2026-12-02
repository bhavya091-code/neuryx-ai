
import json
import chromadb
from sentence_transformers import SentenceTransformer

INPUT_FILE = "chunks.jsonl"
DB_PATH = "./chroma_db"
COLLECTION_NAME = "neuryx_knowledge"

print("Loading embedding model...")

model = SentenceTransformer("all-MiniLM-L6-v2")

client = chromadb.PersistentClient(path=DB_PATH)

collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"}
)

documents = []
metadatas = []
ids = []

print("Reading chunks...")

with open(INPUT_FILE, "r", encoding="utf-8") as file:
    for line in file:
        record = json.loads(line)

        documents.append(record["text"])

        metadatas.append({
            "source": record["source"],
            "filename": record["filename"],
            "relative_path": record["relative_path"],
            "chunk_index": record["chunk_index"]
        })

        ids.append(record["chunk_id"])

print("Creating embeddings and storing them...")

BATCH_SIZE = 64

for start in range(0, len(documents), BATCH_SIZE):
    end = start + BATCH_SIZE

    batch_documents = documents[start:end]
    batch_metadatas = metadatas[start:end]
    batch_ids = ids[start:end]

    embeddings = model.encode(
        batch_documents,
        normalize_embeddings=True
    ).tolist()

    collection.upsert(
        ids=batch_ids,
        documents=batch_documents,
        metadatas=batch_metadatas,
        embeddings=embeddings
    )

print("\n===== VECTOR DATABASE READY =====")
print("Total chunks stored:", collection.count())

