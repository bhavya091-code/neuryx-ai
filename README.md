# Neuryx AI — Multi-Source Investigative RAG Pipeline

Neuryx AI is an end-to-end Retrieval-Augmented Generation (RAG) system designed for cross-source forensic and document investigation across heterogeneous enterprise datasets (PDFs, Word documents, SQLite databases, emails, Slack exports, and system/cloud audit logs).

## Architecture Overview

1. **Multi-Format Ingestion (`source_loader.py`):** Extracts structured records and metadata from `documents/`, `emails/`, `slack/`, `logs/`, and `database/` into `extracted_sources.jsonl`.
2. **Semantic & Granular Chunking (`chunk_data.py`):** Splits narrative documents into overlapping chunks while preserving record-level metadata (`filename`, `page_number`, `line_number`, `record_id`) in `chunks.jsonl`.
3. **Vector Indexing (`build_vector_db.py`):** Embeds text chunks locally using `sentence-transformers` (`all-MiniLM-L6-v2`) and persists cosine-similarity HNSW vectors in `./chroma_db` (`BATCH_SIZE = 256`).
4. **Hybrid Retrieval (`hybrid_search.py`):** Combines three retrieval paths per query:
   - **SQLite Structured Lookup:** Queries relational database tables directly.
   - **Semantic Vector Search:** Retrieves top-k nearest neighbors from ChromaDB.
   - **Exact Keyword Scan:** Scans `chunks.jsonl` for exact entity IDs, URIs, filenames, and log entries.
5. **Grounded Synthesis (`answer_generator.py`):** Uses the `google-genai` SDK to synthesize evidence-backed responses with inline source citations and multi-turn conversation memory.
6. **Interfaces (`app.py` & `chatbot.py`):** Provides both a Streamlit web chat interface (`app.py`) and a multi-line terminal CLI (`chatbot.py`).

---

## Project Structure

```text
F:\ai_rag\
├── mwi_dataset/               # Dataset folder (sibling directory)
│   ├── database/
│   ├── documents/
│   ├── emails/
│   ├── logs/
│   └── slack/
└── neuryx-ai/                 # Application repository
    ├── app.py                 # Streamlit web UI
    ├── chatbot.py             # Multi-line terminal CLI
    ├── source_loader.py       # Raw dataset parser -> extracted_sources.jsonl
    ├── chunk_data.py          # Chunker -> chunks.jsonl
    ├── build_vector_db.py     # ChromaDB embedding builder -> ./chroma_db
    ├── hybrid_search.py       # SQLite + ChromaDB + keyword retriever
    ├── answer_generator.py    # Gemini API grounded answer generator
    ├── requirements.txt       # Python dependencies
    └── .env                   # Local API key (excluded from Git)
```

---

## Setup & Installation

1. **Create and activate a Python 3.10 virtual environment:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

2. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```
   *(If behind a corporate/college SSL proxy, add `--trusted-host pypi.org --trusted-host files.pythonhosted.org`.)*

3. **Configure your Gemini API key:**
   Create a `.env` file in the project root:
   ```env
   GEMINI_API_KEY=your_google_ai_studio_api_key
   ```

4. **Place the dataset:**
   Clone or extract the dataset folder as a sibling directory at `../mwi_dataset` (next to `neuryx-ai`).

---

## Running the Pipeline

### 1. Build the Knowledge Index
Run these three scripts in order whenever indexing a dataset for the first time:
```powershell
python source_loader.py
python chunk_data.py
python build_vector_db.py
```

### 2. Launch the Assistant
- **Web UI (Recommended):**
  ```powershell
  streamlit run app.py
  ```
- **Terminal CLI (Multi-line input—press Enter twice to submit):**
  ```powershell
  python chatbot.py
  ```

---

