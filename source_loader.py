import sys
import json
import csv
import re
from pathlib import Path

from pypdf import PdfReader
from docx import Document

DEFAULT_DATASET_PATH = Path("../mwi_dataset")
OUTPUT_FILE = "extracted_sources.jsonl"

SUPPORTED_EXTENSIONS = {
    ".txt", ".log", ".md", ".csv",
    ".json", ".jsonl", ".pdf", ".docx"
}

CONTENT_KEYS = {"body", "text", "content", "message"}

def get_record_id(record, fallback):
    """Find the original ID from a structured record."""

    id_keys = [
        "email_id",
        "message_id",
        "event_id",
        "txn_id",
        "gateway_ref",
        "user_id",
        "channel_id",
        "id"
    ]

    for key in id_keys:
        if record.get(key) is not None:
            return str(record[key])

    for key,val in record.items():
        if key.lower().endswith("_id") and val is not None:
            return str(val)
    return fallback

def make_text(record):
    """Convert a structured record into searchable text."""

    if not isinstance(record, dict):
        return str(record)

    return json.dumps(record, ensure_ascii=False, indent=2)

def make_record(source, file_path, dataset_root, text, record_id,
                metadata=None, page_number=None,
                line_number=None):

    return {
        "source": source,
        "filename": file_path.name,
        "relative_path": str(
            file_path.relative_to(dataset_root)
        ),
        "record_id": str(record_id),
        "page_number": page_number,
        "line_number": line_number,
        "metadata": metadata or {},
        "text": text
    }

def extract_pdf(file_path, source, dataset_root):
    """Extract each PDF page separately."""

    records = []
    reader = PdfReader(str(file_path))

    for page_index, page in enumerate(reader.pages):
        text = page.extract_text() or ""

        if text.strip():
            records.append(
                make_record(
                    source,
                    file_path,dataset_root,
                    text,
                    f"{file_path.stem}-p{page_index + 1}",
                    page_number=page_index + 1
                )
            )

    return records

def extract_docx(file_path, source, dataset_root):
    """Extract DOCX paragraphs."""

    doc = Document(str(file_path))

    text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())

    if not text.strip():
        return []

    return [
        make_record(
            source,
            file_path, dataset_root,
            text,
            file_path.stem
        )
    ]

def extract_json(file_path, source, dataset_root):
    """Handle both regular JSON and JSONL files."""

    content = file_path.read_text(encoding="utf-8")
    records = []

    try:
        data = json.loads(content)

        if isinstance(data, list):
            items = data
        else:
            items = [data]

        for index, item in enumerate(items, start=1):
            if isinstance(item, dict):
                metadata = {
                    key: value
                    for key, value in item.items()
                    if key not in CONTENT_KEYS
                }
                record_id = get_record_id(
                    item, f"{file_path.stem}-{index}"
                )
            else:
                metadata = {}
                record_id = f"{file_path.stem}-{index}"

            records.append(
                make_record(
                    source,
                    file_path, dataset_root,
                    make_text(item),
                    record_id,
                    metadata=metadata, line_number=index
                )
            )

    except json.JSONDecodeError:
        # Some files use JSONL despite having a .json extension.

        for line_number, line in enumerate(
            content.splitlines(), start=1
        ):
            if not line.strip():
                continue

            try:
                item = json.loads(line)

                if isinstance(item, dict):
                    metadata = {
                        key: value
                        for key, value in item.items()
                        if key not in CONTENT_KEYS
                    }
                    record_id = get_record_id(
                        item, f"{file_path.stem}-line-{line_number}"
                    )
                else:
                    metadata = {}
                    record_id = f"{file_path.stem}-line-{line_number}"

                records.append(
                    make_record(
                        source,
                        file_path, dataset_root,
                        make_text(item),
                        record_id,
                        metadata=metadata,
                        line_number=line_number
                    )
                )

            except json.JSONDecodeError as error:
                print(
                    f"Skipping invalid JSON at "
                    f"{file_path.name}:{line_number}: {error}"
                )

    return records

def extract_csv(file_path, source, dataset_root):
    """Extract every CSV row separately."""

    records = []

    with open(
        file_path, "r", encoding="utf-8-sig", newline=""
    ) as file:

        reader = csv.DictReader(file)

        for row_number, row in enumerate(reader, start=2):
            record_id = get_record_id(
                row, f"{file_path.stem}-line-{row_number}"
            )

            records.append(
                make_record(
                    source,
                    file_path, dataset_root,
                    make_text(row),
                    record_id,
                    metadata=row,
                    line_number=row_number
                )
            )

    return records

def extract_log(file_path, source, dataset_root):
    """Extract log lines individually with line numbers."""

    records = []

    with open(file_path, "r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            records.append(
                make_record(
                    source,
                    file_path, dataset_root,
                    line.strip(),
                    f"{file_path.stem}-line-{line_number}",
                    line_number=line_number
                )
            )

    return records

def extract_text(file_path, source, dataset_root):
    """Extract TXT and Markdown files."""

    text = file_path.read_text(encoding="utf-8")

    if not text.strip():
        return []

    # Preserve a notice or alert reference when present.
    match = re.search(
        r"(?:Notice Ref|Alert ID)\s*:\s*(\S+)",
        text,
        re.IGNORECASE
    )

    record_id = (
        match.group(1) if match
        else file_path.stem
    )

    return [
        make_record(
            source,
            file_path, dataset_root,
            text,
            record_id
        )
    ]

def load_file(file_path, source, dataset_root):
    """Choose the correct extraction method."""

    extension = file_path.suffix.lower()

    try:
        if extension == ".pdf":
            return extract_pdf(file_path, source, dataset_root)

        if extension == ".docx":
            return extract_docx(file_path, source, dataset_root)

        if extension in {".json", ".jsonl"}:
            return extract_json(file_path, source, dataset_root)

        if extension == ".csv":
            return extract_csv(file_path, source, dataset_root)

        if extension == ".log":
            return extract_log(file_path, source, dataset_root)

        if extension in {".txt", ".md"}:
            return extract_text(file_path, source, dataset_root)

    except Exception as error:
        print(f"Could not process {file_path}: {error}")

    return []

def main():
    dataset_root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DATASET_PATH
    if not dataset_root.exists():
        raise FileNotFoundError(f"Dataset directory not found: {dataset_root}")
    all_records = []
    print(f"Scanning dataset directory: {dataset_root.resolve()}")

    for file_path in sorted(dataset_root.rglob("*")):
        if not file_path.is_file():
            continue
        if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        rel_parts = file_path.relative_to(dataset_root).parts
        source = rel_parts[0] if len(rel_parts) > 1 else "root"

        records = load_file(file_path, source, dataset_root)
        all_records.extend(records)
        print(f"[{source}] {file_path.name}: {len(records)} records extracted")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as output:
        for record in all_records:
            output.write(json.dumps(record, ensure_ascii=False) + "\n")

    print("\n===== EXTRACTION COMPLETE =====")
    print("Total records extracted:", len(all_records))
    print("Output file:", OUTPUT_FILE)


if __name__ == "__main__":
    main()