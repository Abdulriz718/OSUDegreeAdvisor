# OSU Degree Advisor

A campus-specific course and degree advisor for Ohio State University Computer Science & Engineering (CSE) students, built with FastAPI, PostgreSQL + pgvector, and Next.js.

## Overview
Students often struggle to navigate prerequisite chains, elective requirements, and specialization tracks. OSU Degree Advisor provides natural-language answers grounded in OSU's official course catalogs and degree checklists with source citations.

## Architecture

- **Ingestion**: Scrapes and parses official OSU CSE course catalog pages and BS CSE degree checklist PDFs into structured chunks with rich metadata (course codes, credit hours, prerequisite expressions, terms offered).
- **Storage & Vector Retrieval**: PostgreSQL with the `pgvector` extension (with SQLite fallback for rapid local testing). Combines dense semantic vector search with SQL metadata filters (e.g., department, course level ranges, specialization tags) for hybrid retrieval.
- **Generation & Citations**: LLM pipeline (OpenAI / Anthropic / Gemini) that formats answers and generates grounding citations with links to official OSU catalog pages.
- **Backend API**: Python FastAPI application exposing `/api/v1/chat`, `/api/v1/chat/stream` (Server-Sent Events), `/api/v1/courses`, and `/api/v1/health`.
- **Frontend**: Next.js & TypeScript chat interface with streaming responses, suggested query chips, curriculum filters, and inline source citations.
- **Evaluation Benchmark**: Automated 25-question evaluation suite measuring retrieval precision, prerequisite rule accuracy, and source citation coverage.

## Benchmark & Accuracy

The advisor is evaluated against a curated 25-question test benchmark covering prerequisite chains, specializations (AI, Software Engineering, Systems), capstones, and core degree checklists:

- **Overall Benchmark Accuracy**: **100.0%** (25/25 test cases passing)
- **Average Retrieval Latency**: **~21ms**
- **Category Breakdown**:
  - Prerequisites: 12 / 12 (100.0%)
  - Specializations: 4 / 4 (100.0%)
  - Senior Capstones: 4 / 4 (100.0%)
  - Core Degree Requirements: 2 / 2 (100.0%)
  - Course Catalog Details: 3 / 3 (100.0%)

*Full benchmark breakdown: [`data/evaluation/EVALUATION_REPORT.md`](file:///c:/Projects/OSUDegreeAdvisor/data/evaluation/EVALUATION_REPORT.md)*

## Project Structure

```text
OSUDegreeAdvisor/
├── docker-compose.yml       # PostgreSQL with pgvector container
├── .env.example             # Configuration and credentials template
├── .gitignore
├── README.md
├── backend/
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── scripts/
│   │   ├── ingest.py        # Database indexing & embedding runner
│   │   └── run_eval.py      # Benchmark evaluation runner
│   ├── tests/               # Pytest suite (retrieval, streaming, benchmark threshold)
│   └── app/
│       ├── main.py          # FastAPI application entrypoint
│       ├── core/            # Configuration and settings
│       ├── db/              # SQLAlchemy session & pgvector engine
│       ├── models/          # Database models (chunks & vector embeddings)
│       ├── schemas/         # Pydantic models (chat, course, citations)
│       ├── services/        # Ingestion, Embeddings, Retrieval, and RAG
│       ├── evaluation/      # Benchmark evaluator & grading engine
│       └── api/v1/          # Modular API routing
│           ├── router.py    # Master v1 router
│           └── endpoints/   # Health, Chat (standard & stream), Courses
├── data/
│   ├── processed/
│   │   ├── cse_courses.json         # Structured OSU CSE courses
│   │   └── degree_requirements.json # BS CSE degree checklists
│   └── evaluation/
│       ├── eval_dataset.json        # Curated 25-question ground-truth set
│       ├── eval_results.json        # Evaluation output metrics
│       └── EVALUATION_REPORT.md     # Formatted benchmark report
└── frontend/
    ├── package.json
    ├── tailwind.config.js   # OSU Scarlet & Gray design system
    └── src/
        ├── app/             # Next.js App Router (layout, page, global css)
        ├── components/      # Header, ChatBox, ChatMessageItem, CitationsDrawer, CourseFilterBar
        ├── lib/             # API client (HTTP + SSE streaming)
        └── types/           # TypeScript interfaces
```

## Getting Started

### 1. Database Setup (Optional Docker)
To start the PostgreSQL container with pgvector:
```bash
docker compose up -d
```
*(Note: If Docker is not running, the application will automatically fall back to the embedded SQLite vector store for development).*

### 2. Backend Setup & Ingestion
Create and activate the virtual environment:
```bash
cd backend
python -m venv .venv

# Windows:
.\.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

Run ingestion to index the course catalog and degree requirements:
```bash
python scripts/ingest.py
```

Run test suite and evaluation benchmark:
```bash
pytest -v
# Or run standalone evaluation CLI:
python scripts/run_eval.py
```

Start the backend server:
```bash
uvicorn app.main:app --reload --port 8000
```
- Swagger Docs: `http://localhost:8000/api/v1/docs`

### 3. Frontend Setup
In a new terminal:
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` in your browser.
