
import os
import json
import csv
from pathlib import Path
from email import policy
from email.parser import BytesParser
from pypdf import PdfReader
from docx import Document

DATASET_PATH = Path("../mwi_dataset")
OUTPUT_FILE = "extracted_sources.jsonl"

SUPPORTED_EXTENSIONS = {
    ".txt", ".log", ".md", ".csv", ".json",
    ".jsonl", ".eml", ".pdf", ".docx"
}


def read_file(file_path):
    extension = file_path.suffix.lower()

    try:
        if extension == ".pdf":
            reader = PdfReader(str(file_path))
            return "\n".join(
                page.extract_text() or "" for page in reader.pages
            )

        elif extension == ".docx":
            doc = Document(str(file_path))
            return "\n".join(p.text for p in doc.paragraphs)

        elif extension == ".csv":
            with open(file_path, "r", encoding="utf-8-sig") as f:
                return "\n".join(
                    json.dumps(row, ensure_ascii=False)
                    for row in csv.DictReader(f)
                )

        elif extension == ".json":
            with open(file_path, "r", encoding="utf-8") as f:
                return json.dumps(
                    json.load(f), ensure_ascii=False, indent=2
                )

        elif extension == ".jsonl":
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()

        elif extension == ".eml":
            with open(file_path, "rb") as f:
                message = BytesParser(policy=policy.default).parse(f)

            parts = [
                f"Subject: {message['subject'] or ''}",
                f"From: {message['from'] or ''}",
                f"To: {message['to'] or ''}"
            ]

            body = message.get_body(preferencelist=("plain",))
            if body:
                parts.append(body.get_content())

            return "\n".join(parts)

        elif extension in {".txt", ".log", ".md"}:
            return file_path.read_text(encoding="utf-8")

    except Exception as error:
        print(f"Could not read {file_path.name}: {error}")

    return None


def main():
    records = []

    for source in ["documents", "emails", "slack", "logs"]:
        source_path = DATASET_PATH / source

        for file_path in source_path.rglob("*"):
            if not file_path.is_file():
                continue

            if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue

            text = read_file(file_path)

            if text and text.strip():
                records.append({
                    "source": source,
                    "filename": file_path.name,
                    "relative_path": str(
                        file_path.relative_to(DATASET_PATH)
                    ),
                    "text": text
                })

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"\nFiles successfully extracted: {len(records)}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
