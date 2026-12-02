
import os
from dotenv import load_dotenv
from google import genai

# Load environment variables
load_dotenv()

# Connect to Gemini
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")

client = genai.Client(api_key=api_key)

MODEL_NAME = "gemini-3.5-flash-lite"


def generate_answer(question, evidence):

    prompt = f"""
You are Neuryx AI, an enterprise investigation assistant.

Your job is to answer questions using only the evidence provided below.

USER QUESTION:
{question}

RETRIEVED EVIDENCE:
{evidence}

IMPORTANT RULES:

1. Use only the retrieved evidence.
2. Never invent names, amounts, dates, decisions or facts.
3. Include citations next to the claims they support.
4. Use these citation formats:
   Documents: [DOC: filename#p2]
   Database: [SQL: table:primary_key]
   Logs: [LOG: filename:line_number]
   Emails: [EMAIL: email_id]
   Slack: [SLACK: message_id]
5. If evidence is insufficient, clearly say what is missing.
6. If sources conflict, explain the conflict.
7. Give a clear, structured answer.
8. Do not create fake citations.
9. Carefully identify exactly what the question asks about.
10. Approval of a financial report is NOT the same as approval
    of a creator payout.
11. When a SQL JOIN provides an approver_name for a payout,
    use that name as the evidence for who approved the payout.
12. Do not include unrelated approvals in the final answer.
13. Answer the exact question first, then provide supporting details.
14. Keep the answer concise but include all relevant citations.

Write the final answer:
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    return response.text


if __name__ == "__main__":
    print("Neuryx AI answer generator loaded successfully.")
