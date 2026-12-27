# Progress

Done: ingest, search, eligibility, answers and API, web app, benchmarks, tests, browser check.

Open:
- Written answers have only been tested against a fake local model. Add a key to `.env`, then run
  `python benchmarks/answer_benchmark.py` to score a real one.
- The benchmark questions were written and labelled by an AI assistant. Have a few CSE students add
  and check questions.
- Stretch: live seat availability. OSU's class-search API already returns sections.
