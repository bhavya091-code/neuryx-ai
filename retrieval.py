
import chromadb
from sentence_transformers import SentenceTransformer

DB_PATH = "./chroma_db"
COLLECTION_NAME = "neuryx_knowledge"
MODEL_NAME = "all-MiniLM-L6-v2"

TOP_K = 5

print("Loading embedding model...")
model = SentenceTransformer(MODEL_NAME)

print("Connecting to vector database...")
client = chromadb.PersistentClient(path=DB_PATH)

collection = client.get_collection(
    name=COLLECTION_NAME
)

print("Retrieval system ready!")
print("Total chunks available:", collection.count())


def search_knowledge(question, top_k=TOP_K):

    # Convert the question into an embedding.
    question_embedding = model.encode(
        question,
        normalize_embeddings=True
    ).tolist()

    # Search for the most relevant chunks.
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=top_k
    )

    retrieved_chunks = []

    for index in range(len(results["ids"][0])):

        metadata = results["metadatas"][0][index]

        chunk = {
            "text": results["documents"][0][index],
            "source": metadata.get("source"),
            "filename": metadata.get("filename"),
            "relative_path": metadata.get("relative_path"),
            "record_id": metadata.get("record_id"),
            "page_number": metadata.get("page_number"),
            "line_number": metadata.get("line_number"),
            "distance": results["distances"][0][index]
        }

        retrieved_chunks.append(chunk)

    return retrieved_chunks


def main():

    print("\n===== NEURYX AI SEARCH =====")
    print("Type 'exit' to stop.")

    while True:

        question = input("\nEnter your question: ").strip()

        if question.lower() == "exit":
            print("Closing search system...")
            break

        if not question:
            print("Please enter a question.")
            continue

        results = search_knowledge(question)

        print("\n===== SEARCH RESULTS =====")

        if not results:
            print("No relevant information found.")
            continue

        for index, result in enumerate(results, start=1):

            print(f"\n--- Result {index} ---")
            print("Source:", result["source"])
            print("File:", result["filename"])
            print("Record ID:", result["record_id"])
            print("Page:", result["page_number"])
            print("Line:", result["line_number"])
            print("Distance:", round(result["distance"], 4))
            print("\nContent:")
            print(result["text"])


if __name__ == "__main__":
    main()
