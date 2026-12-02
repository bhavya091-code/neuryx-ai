
import os

DOCUMENTS_PATH = "../mwi_dataset/documents"

print("\n===== DOCUMENT FILES =====\n")

for root, dirs, files in os.walk(DOCUMENTS_PATH):
    for file in files:
        file_path = os.path.join(root, file)

        print("File:", file)
        print("Path:", file_path)
        print("-" * 50)
