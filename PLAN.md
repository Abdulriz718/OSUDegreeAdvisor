# Rebuild plan

Goal: answers come from OSU's real data, search runs in Postgres, code decides eligibility, the LLM only explains.

1. Ingest: OSU class-search API and official degree pages into Postgres + pgvector.
2. Search: exact course-number lookup plus pgvector ranking with SQL filters. Refuse when nothing is relevant.
   Full-text fusion was tried on dev questions and dropped because it did not beat vectors alone.
3. Eligibility: parse prerequisite text into AND/OR rules; unparsed text becomes "check with an advisor", never "yes".
4. Answers: numbered sources, streamed LLM text, catalog-only answer when no LLM is available.
5. Evaluation: tune on dev questions only, score once on held-out questions.

Status lives in PROGRESS.md.
