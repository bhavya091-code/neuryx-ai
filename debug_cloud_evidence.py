
import json

SEARCH_TERMS = [
    "public-read",
    "webrtc_sdk",
    "payout_ledger",
    "GET_OBJECT",
    "PUT_BUCKET_ACL",
    "anonymous",
    "mwi-staging",
]

matches = []

with open("chunks.jsonl", "r", encoding="utf-8") as file:

    for line in file:
        chunk = json.loads(line)
        content = chunk.get("text", "")

        matched_terms = [
            term for term in SEARCH_TERMS
            if term.lower() in content.lower()
        ]

        if matched_terms:
            matches.append({
                "score": len(matched_terms),
                "terms": matched_terms,
                "source": chunk.get("source"),
                "filename": chunk.get("filename"),
                "record_id": chunk.get("record_id"),
                "line_number": chunk.get("line_number"),
                "page_number": chunk.get("page_number"),
                "text": content[:600]
            })

matches.sort(
    key=lambda item: item["score"],
    reverse=True
)

print("\n===== CLOUD SECURITY EVIDENCE =====")
print("Matching chunks:", len(matches))

for item in matches[:20]:
    print("\n" + "=" * 60)
    print("Matched terms:", item["terms"])
    print("Source:", item["source"])
    print("File:", item["filename"])
    print("Record ID:", item["record_id"])
    print("Line:", item["line_number"])
    print("Page:", item["page_number"])
    print("Text:", item["text"])

