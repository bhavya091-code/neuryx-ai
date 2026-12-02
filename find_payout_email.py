
import json

found = False

with open("chunks.jsonl", "r", encoding="utf-8") as file:
    for line in file:
        chunk = json.loads(line)

        if chunk.get("record_id") == "EM-0013":
            found = True
            print("EMAIL:", chunk.get("record_id"))
            print("SOURCE:", chunk.get("source"))
            print("TEXT:", chunk.get("text", "")[:700])
            print("-" * 40)

if not found:
    print("EM-0013 NOT FOUND IN CHUNKS")
