# OSU Degree Advisor

Ask what you need before a CSE course, whether you can take it yet, or what a specialization
requires. Answers cite the OSU page they came from.

Unofficial student project. Check with an academic advisor before you enroll.

## How it works

1. **Data.** 125 CSE courses from OSU's class-search API and 18 sections from the official BS CSE
   requirement pages, stored in Postgres with pgvector.
2. **Search.** Course numbers are looked up directly. Everything else is ranked by vector similarity,
   with SQL filters for course level and specialization. If nothing is similar enough, the app says so.
3. **Eligibility.** OSU's prerequisite sentences are parsed into AND/OR rules and checked in code.
   Text the parser can't read becomes a condition to confirm, never a yes.
4. **Answers.** A language model explains the result from numbered sources and streams it. It is told
   the verdict and doesn't decide it. With no model, or a slow one, you get the catalog text.

FastAPI, Postgres + pgvector, Next.js, TypeScript.

## Results

Measured once on questions kept separate from the ones used for tuning.

| | This version | First version |
|---|---|---|
| Right course in the top 5, 80 questions that never name a course number | **92.5%** | 63.7% |
| Correct "can I take it?" verdict, 119 cases over 40 unseen courses | **95.0%** | not supported |
| Off-topic questions refused | 39 of 40 | not measured |

An AI assistant wrote the questions, so treat these as a starting point.
[Method and caveats](backend/benchmarks/README.md).

## Run it

You need Python 3.11+ and Node 20.9+. No Docker or API key required.

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000
```

The first start downloads a small embedding model and builds the index. In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000. API docs are at http://localhost:8000/docs.

To get written answers, copy `.env.example` to `.env` and set `LLM_API_KEY` and `LLM_MODEL`.
Any OpenAI-compatible API works.

## Test it

```bash
cd backend
pytest
python benchmarks/retrieval_benchmark.py
python benchmarks/eligibility_benchmark.py
python benchmarks/answer_benchmark.py
```

After downloading a new catalog with `python benchmarks/fetch_catalog.py`, run `python scripts/ingest.py`.

## Limits

- Only CSE courses are indexed. Math and Stat prerequisites are checked, but not described.
- "Listed in" shows terms OSU has scheduled. It doesn't predict future ones.
- Grades and permission from an instructor can't be verified, so they are shown as things to confirm.
