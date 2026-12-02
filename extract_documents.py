
import os
from pypdf import PdfReader
from docx import Document

DOCUMENTS_PATH = "../mwi_dataset/documents"

def extract_text(file_path):
    extension = os.path.splitext(file_path)[1].lower()

    if extension == ".pdf":
        reader = PdfReader(file_path)
        return "\n".join(
            page.extract_text() or "" for page in reader.pages
        )

    elif extension == ".docx":
        document = Document(file_path)
        return "\n".join(
            paragraph.text for paragraph in document.paragraphs
        )

    elif extension in [".txt", ".md"]:
        with open(file_path, "r", encoding="utf-8") as file:
            return file.read()

    return None


print("\n===== EXTRACTED DOCUMENT TEXT =====")

for root, dirs, files in os.walk(DOCUMENTS_PATH):
    for filename in files:
        file_path = os.path.join(root, filename)

        text = extract_text(file_path)

        if text is not None:
            print(f"\n\nDOCUMENT: {filename}")
            print("-" * 60)
            print(text[:2000])

print("\nDocument extraction complete!")
