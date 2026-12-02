
from hybrid_search import hybrid_search
from answer_generator import generate_answer


def format_evidence(sql_results, vector_results):
    evidence = []

    # Add SQL database results
    evidence.append("===== SQL DATABASE RESULTS =====")

    for result in sql_results:
        table = result["table"]
        data = result["data"]

        evidence.append(
            f"Table: {table}\n"
            f"Database record: {data}"
        )

    # Add document, email, Slack and log results
    evidence.append("\n===== DOCUMENT AND COMMUNICATION RESULTS =====")

    for result in vector_results:
        source = result.get("source", "")
        filename = result.get("filename", "")
        record_id = result.get("record_id", "")
        page = result.get("page_number")
        line = result.get("line_number")
        content = result.get("text", "")

        # Build the correct citation format
        if source == "documents" and page:
            citation = f"[DOC: {filename}#p{page}]"

        elif source == "emails" and str(record_id).startswith("EM-"):
            citation = f"[EMAIL: {record_id}]"

        elif source == "slack" and str(record_id).startswith("SL-"):
            citation = f"[SLACK: {record_id}]"

        elif source == "logs" and line:
            citation = f"[LOG: {filename}:{line}]"

        else:
            citation = "[SOURCE: citation details unavailable]"

        evidence.append(
            f"Source: {source}\n"
            f"Citation: {citation}\n"
            f"Content: {content}"
        )

    return "\n\n".join(evidence)


def ask_neuryx(question):

    print("\nSearching the knowledge base...")

    # Search SQL and vector database
    sql_results, vector_results = hybrid_search(question)
    print("\n===== RETRIEVAL DEBUG =====")

    print("\nSQL RECORDS:")
    for result in sql_results:
        print(result)

    print("\nVECTOR RECORDS:")
    for result in vector_results:
        print("Source:", result.get("source"))
        print("File:", result.get("filename"))
        print("Record ID:", result.get("record_id"))
        print("Text:", result.get("text", "")[:400])
        print("-" * 50)

    # Combine the evidence
    evidence = format_evidence(sql_results, vector_results)

    if not sql_results and not vector_results:
        print("\nNo relevant evidence found.")
        return

    print("Generating answer with Gemini...")

    # Generate answer using Gemini
    answer = generate_answer(question, evidence)

    print("\n===== NEURYX AI ANSWER =====\n")
    print(answer)


if __name__ == "__main__":

    print("================================")
    print("       NEURYX AI CHATBOT")
    print("================================")

    while True:
        question = input("\nAsk a question (or type 'exit'): ")

        if question.lower().strip() == "exit":
            print("Neuryx AI stopped.")
            break

        if not question.strip():
            continue

        try:
            ask_neuryx(question)

        except Exception as error:
            print("\nSomething went wrong:")
            print(error)
