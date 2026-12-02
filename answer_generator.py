import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")

client = genai.Client(api_key=api_key)
MODEL_NAME = "gemini-3.5-flash-lite"


def generate_answer(question, evidence, chat_history=None):
    history_block = ""
    if chat_history:
        formatted_turns = "\n".join(
            f"User: {turn['question']}\nAssistant: {turn['answer']}"
            for turn in chat_history[-3:]
        )
        history_block = f"\nRECENT CONVERSATION CONTEXT:\n{formatted_turns}\n"

    prompt = f"""
You are Neuryx AI, an enterprise investigation assistant.
Answer the user's question accurately using ONLY the retrieved evidence below.
{history_block}
USER QUESTION:
{question}

RETRIEVED EVIDENCE:
{evidence}

STRICT INVESTIGATION RULES:
1. Use ONLY facts explicitly present in the retrieved evidence. Never invent names, amounts, dates, IDs, or decisions.
2. Place exact citations immediately next to every claim they support using ONLY the citation tags provided in the evidence:
   - Documents: [DOC: filename#p2]
   - Database: [SQL: table:primary_key]
   - Logs / JSON / CSV: [LOG: filename:line_number]
   - Emails: [EMAIL: email_id]
   - Slack: [SLACK: message_id]
3. Never invent or alter citation tags.
4. Distinguish carefully between general policy/report approvals and specific transaction, payout, or configuration approvals.
5. When a database record references an employee or approver ID (e.g., EMP-040), cross-reference the employee table in the evidence to include their full name and role.
6. If sources conflict (e.g., a policy rule vs. an actual database state or override email), highlight the conflict clearly.
7. If the retrieved evidence is insufficient to answer part or all of the question, state explicitly what is missing.
8. Lead with a direct, structured answer to the exact question asked, followed by a "Supporting Evidence" breakdown grouped by source type.

Write the final answer:
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )
    return response.text