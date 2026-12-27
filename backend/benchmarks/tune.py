"""Choose the refusal cutoff on development questions: python benchmarks/tune.py"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from app.services.search import search

questions = json.loads((HERE / "dev_questions.json").read_text(encoding="utf-8"))
best, hits = {}, 0
for q in questions:
    courses, degree = search(q["question"], "course", 125), search(q["question"], "degree", 18)
    best[q["id"]] = max(d.similarity for d in courses + degree)
    if q["type"] == "course":
        hit = any(d.code in q["relevant"] for d in courses[:5])
        hits += hit
        if not hit:
            print("miss:", q["question"], [d.code for d in courses[:5]])

in_scope = sorted((best[q["id"]], q["question"]) for q in questions if q["type"] != "out_of_scope")
outside = sorted(((best[q["id"]], q["question"]) for q in questions if q["type"] == "out_of_scope"), reverse=True)
print("hit@5 on dev:", hits, "of", sum(q["type"] == "course" for q in questions))
print("lowest in-scope:", [(round(s, 3), t) for s, t in in_scope[:6]])
print("highest out-of-scope:", [(round(s, 3), t) for s, t in outside[:8]])
for cutoff in [x / 200 for x in range(106, 140, 2)]:
    kept = sum(s >= cutoff for s, _ in in_scope) / len(in_scope)
    refused = sum(s < cutoff for s, _ in outside) / len(outside)
    print(f"cutoff {cutoff:.3f}: answers {kept:.0%} of in-scope, refuses {refused:.0%} of out-of-scope")
