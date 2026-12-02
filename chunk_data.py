
import json
import hashlib

INPUT_FILE = "extracted_sources.jsonl"
OUTPUT_FILE = "chunks.jsonl"

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200


def split_into_chunks(text):
    chunks = []
    start = 0

    while start < len(text):
        end = start + CHUNK_SIZE
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        start += CHUNK_SIZE - CHUNK_OVERLAP

    return chunks


def create_chunk_id(record, chunk_index):
    unique_value = (
        record["relative_path"]
        + "|"
        + record["record_id"]
        + "|"
        + str(record.get("page_number"))
        + "|"
        + str(record.get("line_number"))
        + "|"
        + str(chunk_index)
    )

    return hashlib.sha256(
        unique_value.encode("utf-8")
    ).hexdigest()


def main():
    total_chunks = 0

    with open(INPUT_FILE, "r", encoding="utf-8") as source_file, \
         open(OUTPUT_FILE, "w", encoding="utf-8") as output_file:

        for line in source_file:
            record = json.loads(line)

            chunks = split_into_chunks(record["text"])

            for index, chunk in enumerate(chunks):

                chunk_record = {
                    "source": record["source"],
                    "filename": record["filename"],
                    "relative_path": record["relative_path"],
                    "record_id": record["record_id"],
                    "page_number": record.get("page_number"),
                    "line_number": record.get("line_number"),
                    "metadata": record.get("metadata", {}),
                    "chunk_id": create_chunk_id(record, index),
                    "chunk_index": index,
                    "text": chunk
                }

                output_file.write(
                    json.dumps(chunk_record, ensure_ascii=False) + "\n"
                )

                total_chunks += 1

    print("\n===== CHUNKING COMPLETE =====")
    print("Total chunks created:", total_chunks)
    print("Saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
