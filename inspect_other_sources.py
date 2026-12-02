
import os

DATASET_PATH = "../mwi_dataset"

FOLDERS = ["emails", "slack", "logs"]

print("\n===== OTHER DATA SOURCES =====")

for folder in FOLDERS:
    folder_path = os.path.join(DATASET_PATH, folder)

    print(f"\n{'=' * 50}")
    print(f"SOURCE: {folder.upper()}")
    print("=" * 50)

    for root, dirs, files in os.walk(folder_path):
        for filename in files:
            file_path = os.path.join(root, filename)
            extension = os.path.splitext(filename)[1].lower()

            print(f"File: {filename}")
            print(f"Format: {extension or 'No extension'}")
