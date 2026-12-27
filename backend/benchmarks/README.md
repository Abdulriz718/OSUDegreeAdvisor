# Benchmarks

Run from `backend/`. Settings are tuned on `dev_questions.json`; everything else is held out.

| Script | Measures | First held-out run |
|---|---|---|
| `retrieval_benchmark.py` | Is a right course in the top 5? 80 questions that never name a course number, 125 courses | 74/80 (92.5%). Original code: 51/80 (63.7%). BM25: 65/80 (81.2%) |
| same script | Off-topic questions refused | 39/40 |
| `eligibility_benchmark.py` | "Can I take X?" verdicts on 40 courses not seen while writing the parser | 113/119 (95.0%), one false "eligible" |
| `answer_benchmark.py` | Whole answers: source, verdict, facts, citations, refusal. No LLM | 33/35 (94.3%) |
| same script, `gemini-3.5-flash-lite` | Same checks on the model's own text. 28 of 30 answers; 2 fell back to catalog text | 28/33 (84.8%) |

## Read this before quoting a number

- The 95% interval for the hit@5 gain over the original code is +17.5 to +40.0 points.
- Eligibility now scores 119/119 because the misses were fixed after the first run. Quote 113/119.
  The answer benchmark now scores 35/35 for the same reason. Quote 33/35.
- All 5 Gemini misses are citations the app could not read: four in combined brackets such as `[1, 2]`, one answer cut
  off early. It stated no course number that was missing from its sources. The two fallbacks were a
  server error and a timeout, and are left out of the 33.
  The app now splits combined brackets. A rerun scored 30/30 with 5 fallbacks. Quote 28/33: the
  rerun only shows the fix works.
- Median time to Gemini's first word was 1.0 s. The slowest was 3.4 s, close to the 3.5 s limit.
- An AI assistant wrote and labelled the questions. They are not real student questions.
- BM25 plus vectors scored 75/80, one question better than vectors alone (74/80). On the dev
  questions full-text fusion did not help, so the simpler search stayed.
- The refusal check only looks at whether search found something relevant. The one miss was
  "What are the requirements for a biology degree?". It also wrongly refused 1 of the 80 real questions.

`baseline_v0.py` is the first version of this project's search, kept for comparison.
`fetch_catalog.py` downloads a fresh catalog from OSU. `tune.py` picks the relevance cutoff.
