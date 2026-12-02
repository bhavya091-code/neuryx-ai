
import chromadb
from sentence_transformers import SentenceTransformer

DB_PATH = "./chroma_db"
COLLECTION_NAME = "neuryx_knowledge"

print("Loading embedding model...")

model = SentenceTransformer("all-MiniLM-L6-v2")

client = chromadb.PersistentClient(path=DB_PATH)

collection = client.get_collection(
    name=COLLECTION_NAME
)

print("Retrieval system ready!")
print("Total stored chunks:", collection.count())


def search_knowledge(question, number_of_results=5):

    # Convert the question into an embedding
    question_embedding = model.encode(
        [question],
        normalize_embeddings=True
    ).tolist()

    # Search ChromaDB
    results = collection.query(
        query_embeddings=question_embedding,
        n_results=min(number_of_results, collection.count())
    )

    print("\n===== SEARCH RESULTS =====")

    for i in range(len(results["documents"][0])):

        print(f"\nRESULT {i + 1}")
        print("-" * 50)

        print("Source:", results["metadatas"][0][i]["source"])
        print("File:", results["metadatas"][0][i]["filename"])
        print("Chunk:", results["metadatas"][0][i]["chunk_index"])

        print("\nRelevant text:")
        print(results["documents"][0][i])

        print("\nDistance:", results["distances"][0][i])


while True:

    question = input("\nAsk Neuryx a question (type exit to stop): ")

    if question.lower() == "exit":
        print("Exiting Neuryx retrieval system.")
        break

    if not question.strip():
        continue

    search_knowledge(question)
