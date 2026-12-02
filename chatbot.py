from hybrid_search import hybrid_search
from answer_generator import generate_answer


def build_citation(result):
    source = str(result.get("source", "")).lower()
    filename = result.get("filename", "")
    record_id = str(result.get("record_id", ""))
    page = result.get("page_number")
    line = result.get("line_number")

    if page is not None:
        return f"[DOC: {filename}#p{page}]"
    if record_id.startswith("EM-") or source == "emails":
        return f"[EMAIL: {record_id}]"
    if record_id.startswith("SL-") or source == "slack":
        return f"[SLACK: {record_id}]"
    if line is not None:
        return f"[LOG: {filename}:{line}]"
    return f"[DOC: {filename} ({record_id})]"


def format_evidence(sql_results, vector_results):
    evidence = ["===== SQL DATABASE RESULTS ====="]

    for result in sql_results:
        table = result.get("table", "unknown")
        citation = result.get("citation", f"[SQL: {table}]")
        data = result.get("data", {})
        evidence.append(
            f"Citation: {citation}\n"
            f"Table: {table}\n"
            f"Database record: {data}"
        )

    evidence.append("\n===== DOCUMENT AND COMMUNICATION RESULTS =====")

    for result in vector_results:
        citation = build_citation(result)
        evidence.append(
            f"Source: {result.get('source', '')}\n"
            f"Citation: {citation}\n"
            f"Content: {result.get('text', '')}"
        )

    return "\n\n".join(evidence)


def ask_neuryx(question, chat_history):
    print("\nSearching the knowledge base...")
    sql_results, doc_results = hybrid_search(question)

    print(f"Retrieved {len(sql_results)} SQL rows and {len(doc_results)} document/log records.")

    if not sql_results and not doc_results:
        print("\nNo relevant evidence found.")
        return

    evidence = format_evidence(sql_results, doc_results)

    print("Generating answer with Gemini...")
    answer = generate_answer(question, evidence, chat_history=chat_history)

    chat_history.append({"question": question, "answer": answer})

    print("\n===== NEURYX AI ANSWER =====\n")
    print(answer)

def read_multiline_question():
    print("\nAsk a question (press Enter twice to submit, or type 'exit'):")
    lines = []
    while True:
        line = input("> " if not lines else "  ")
        if not lines and line.lower().strip() == "exit":
            return "exit"
        if line == "":
            if lines:
                break
            continue
        lines.append(line)
    return " ".join(lines)

if __name__ == "__main__":
    print("================================")
    print("       NEURYX AI CHATBOT")
    print("================================")

    history = []

    while True:
        question = read_multiline_question()

        if question == "exit":
            print("Neuryx AI stopped.")
            break

        try:
            ask_neuryx(question, history)
        except Exception as error:
            print("\nSomething went wrong:")
            print(error)

