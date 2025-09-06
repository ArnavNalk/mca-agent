# INSTRUCTIONS.md

##  Prerequisites

1. **Python (>=3.9, <=3.12)**  
   Recommended: Python 3.11 or 3.12.

2. **Virtual environment**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
Dependencies

bash
Copy code
pip install -r requirements.txt
OCR tools (for scanned PDFs)

macOS:

bash
Copy code
brew install ocrmypdf tesseract ghostscript
Linux:

bash
Copy code
sudo apt-get install ocrmypdf tesseract-ocr ghostscript
## Repo structure
graphql
Copy code
mca-agent/
├── backend/           # FastAPI app + retriever logic
├── data/
│   ├── raw/           # PLACE YOUR PDF FILES HERE
│   ├── interim/       # auto-generated parsed JSONL
│   ├── processed/     # auto-generated chunks
│   └── index/         # auto-generated retrieval index
├── requirements.txt
├── README.md
└── INSTRUCTIONS.md
📝 Data setup
Place MCA Annual Reports PDFs in data/raw/
Example:

MCA_AR2007-2008.pdf

MCA_AR2012-2013.pdf

MCA_AR2020-2021.pdf

Create data/manifest.json

json
Copy code
[
  {"doc_id": "mca-2007", "year": 2007, "title": "MCA Annual Report 2007", "path": "data/raw/MCA_AR2007-2008.pdf"},
  {"doc_id": "mca-2012", "year": 2012, "title": "MCA Annual Report 2012", "path": "data/raw/MCA_AR2012-2013.pdf"},
  {"doc_id": "mca-2020", "year": 2020, "title": "MCA Annual Report 2020", "path": "data/raw/MCA_AR2020-2021.pdf"}
]
Verify manifest

bash
Copy code
python3 backend/ingestion/verify_manifest.py
Parse PDFs → JSONL

bash
Copy code
python3 backend/ingestion/parse_pdf.py
Chunk parsed text

bash
Copy code
python3 backend/chunkers/chapters.py
Build retrieval index

bash
Copy code
python3 backend/indexers/build_index.py
## Run backend
bash
Copy code
python3 -m uvicorn backend.app:app --reload --port 8000
Check health:

bash
Copy code
curl http://127.0.0.1:8000/health
Run a query:

bash
Copy code
curl -s -X POST http://127.0.0.1:8000/query \
  -H "Content-Type: application/json" \
  -d '{"q":"Explain the renaming of the Ministry in 2007","top_k":6}'
🤖 Local LLM (optional)
We use Ollama for free local inference.

Install Ollama

bash
Copy code
brew install --cask ollama
Pull a model

bash
Copy code
ollama pull gemma:2b
Create .env

ini
Copy code
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=gemma:2b
OLLAMA_MAX_TOKENS=700
TEMPERATURE=0.2

## Notes
Do not commit PDFs, OCR outputs, or index files — they are too large for GitHub.

Every new user must:

Put PDFs into data/raw/

Rebuild the pipeline using the steps above.

.env is excluded by .gitignore and must be created locally.