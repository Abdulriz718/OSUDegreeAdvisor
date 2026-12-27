# Progress

Done: ingest, search, eligibility, answers and API, web app, benchmarks, tests, browser check,
written answers with a real model (Gemini 3.5 Flash-Lite, free tier).

Open:
- On the free tier Gemini sometimes misses the 3.5 s limit or returns an error: 2 of 30 answers in one
  run, 5 of 30 in the next. Students then see catalog text. `LLM_TIMEOUT_SECONDS` raises the limit.
- The benchmark questions were written and labelled by an AI assistant. Have a few CSE students add
  and check questions.
- Stretch: live seat availability. OSU's class-search API already returns sections.
