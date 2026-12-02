
import json
import csv
from pathlib import Path

DATASET_PATH = Path("../mwi_dataset")



def inspect_json(file_path):
    print(f"\nFILE: {file_path.name}")

    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    try:
        data = json.loads(content)
        print("Format: Regular JSON")

        if isinstance(data, dict):
            print("Top-level keys:", list(data.keys()))

        elif isinstance(data, list):
            print("Total records:", len(data))

            if data:
                print("First record:")
                print(json.dumps(data[0], indent=2)[:1500])

    except json.JSONDecodeError:
        print("Regular JSON failed. Trying JSONL...")

        records = []

        for line in content.splitlines():
            if line.strip():
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    print("Could not parse one line.")
        
        print("Format: JSONL")
        print("Total records:", len(records))

        if records:
            print("First record:")
            print(json.dumps(records[0], indent=2)[:1500])



def inspect_csv(file_path):
    print(f"\nFILE: {file_path.name}")

    with open(file_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        print("Columns:", reader.fieldnames)
        print("First record:", next(reader, None))


def inspect_log(file_path):
    print(f"\nFILE: {file_path.name}")

    with open(file_path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i == 5:
                break
            print(line.rstrip())


def main():
    folders = ["emails", "slack", "logs"]

    for folder in folders:
        folder_path = DATASET_PATH / folder

        for file_path in sorted(folder_path.rglob("*")):
            if not file_path.is_file():
                continue

            ext = file_path.suffix.lower()

            if ext == ".json":
                try:
                    inspect_json(file_path)
                except Exception as error:
                    print(f"Could not inspect {file_path.name}: {error}")

            elif ext == ".csv":
                inspect_csv(file_path)

            elif ext in {".log", ".txt"}:
                inspect_log(file_path)


if __name__ == "__main__":
    main()
