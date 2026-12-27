"""Score course search on held-out questions, against the original code and BM25.

    python benchmarks/retrieval_benchmark.py

  * Headline: "app" vs "original" on the 80 descriptive questions, which never name
    a course number. The 20 that do are easy and reported separately.
  * The app is scored through the same functions the API calls.
  * Settings were chosen on dev_questions.json only.
  * A hit means at least one relevant course is in the top k.
"""
import json
import math
import random
import re
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

from baseline_v0 import BaselineV0

from app.core.config import ROOT, settings
from app.services.search import find_courses, relevant, search

STOPWORDS = set(
    "a an and are as at be but by can class course courses do does for from how i i'm in is it me "
    "my of on or so that the there this to want was what what's when where which who with you".split()
)


def load(name: str) -> list[dict]:
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def app_search(question: str) -> list[str]:
    named = [m.code for m in find_courses(question)]
    return list(dict.fromkeys(named + [d.code for d in search(question, "course", 10)]))


class BM25:
    def __init__(self, catalog, k1=1.5, b=0.75):
        docs = [Counter(self.words(f"{c['title']}. {c['description']}")) for c in catalog]
        average = sum(sum(d.values()) for d in docs) / len(docs)
        seen_in = Counter(t for d in docs for t in d)
        self.codes, self.weights = [c["code"] for c in catalog], []
        for d in docs:
            norm = k1 * (1 - b + b * sum(d.values()) / average)
            self.weights.append({
                t: math.log(1 + (len(docs) - seen_in[t] + 0.5) / (seen_in[t] + 0.5)) * f * (k1 + 1) / (f + norm)
                for t, f in d.items()
            })

    @staticmethod
    def words(text):
        return [t for t in re.findall(r"[a-z0-9+#]+", text.lower()) if t not in STOPWORDS]

    def __call__(self, question):
        scores = [(sum(w.get(t, 0) for t in self.words(question)), c) for w, c in zip(self.weights, self.codes)]
        return [c for s, c in sorted(scores, key=lambda x: -x[0]) if s > 0]


def hybrid(bm25):
    def run(question):
        scores = Counter()
        for ranking in (bm25(question), [d.code for d in search(question, "course", 200)]):
            for rank, code in enumerate(ranking, 1):
                scores[code] += 1 / (60 + rank)
        return [c for c, _ in scores.most_common()]
    return run


def evaluate(system, questions):
    system(questions[0]["question"])  # warm-up, not timed
    rows = []
    for q in questions:
        start = time.perf_counter()
        ranked = system(q["question"])
        ms = (time.perf_counter() - start) * 1000
        rank = next((i for i, c in enumerate(ranked[:10], 1) if c in q["relevant"]), None)
        rows.append({"id": q["id"], "type": q["type"], "rank": rank, "ms": round(ms, 2), "top5": ranked[:5]})
    return rows


def summarize(rows):
    ms = sorted(r["ms"] for r in rows)
    return {
        "n": len(rows),
        "hit@1": sum(r["rank"] == 1 for r in rows) / len(rows),
        "hit@5": sum((r["rank"] or 99) <= 5 for r in rows) / len(rows),
        "mrr@10": sum(1 / r["rank"] for r in rows if r["rank"]) / len(rows),
        "p50_ms": statistics.median(ms),
        "p95_ms": ms[math.ceil(0.95 * len(ms)) - 1],
    }


def paired_ci(a, b, rounds=10_000):
    """95% bootstrap interval for the hit@5 difference b - a on the same questions."""
    diffs = [((y["rank"] or 99) <= 5) - ((x["rank"] or 99) <= 5) for x, y in zip(a, b)]
    rng = random.Random(0)
    means = sorted(sum(rng.choices(diffs, k=len(diffs))) / len(diffs) for _ in range(rounds))
    return means[int(0.025 * rounds)], means[int(0.975 * rounds)]


def main():
    catalog = json.loads((ROOT / "data/raw/osu_cse_catalog.json").read_text(encoding="utf-8"))
    questions, off_topic = load("retrieval_questions.json"), load("refusal_questions.json")
    bm25 = BM25(catalog)
    systems = {"original": BaselineV0(catalog), "bm25": bm25, "bm25+vector": hybrid(bm25), "app": app_search}
    rows = {name: evaluate(system, questions) for name, system in systems.items()}

    report = {"courses": len(catalog), "results": {}}
    for kind in ("descriptive", "names_course"):
        print(f"\n{kind} questions, {len(catalog)} courses")
        print(f"{'system':<13}{'n':>4}{'hit@1':>8}{'hit@5':>8}{'mrr@10':>8}{'p50 ms':>9}{'p95 ms':>9}")
        for name in systems:
            s = summarize([r for r in rows[name] if r["type"] == kind])
            report["results"][f"{kind}/{name}"] = s
            print(f"{name:<13}{s['n']:>4}{s['hit@1']:>8.1%}{s['hit@5']:>8.1%}{s['mrr@10']:>8.3f}{s['p50_ms']:>9.1f}{s['p95_ms']:>9.1f}")
    pick = lambda name: [r for r in rows[name] if r["type"] == "descriptive"]
    low, high = paired_ci(pick("original"), pick("app"))
    report["app_minus_original_hit@5_ci95"] = [low, high]
    print(f"\napp - original, hit@5, descriptive: 95% CI [{low:+.1%}, {high:+.1%}]")

    answered = lambda q: bool(relevant(search(q["question"], "course", 5) + search(q["question"], "degree", 2)))
    wrongly_answered = [q["question"] for q in off_topic if answered(q)]
    wrongly_refused = [q["question"] for q in questions if q["type"] == "descriptive" and not answered(q)]
    report["refusal"] = {
        "cutoff": settings.MIN_SIMILARITY, "off_topic": len(off_topic),
        "wrongly_answered": wrongly_answered, "wrongly_refused": wrongly_refused,
    }
    print(f"refused {len(off_topic) - len(wrongly_answered)}/{len(off_topic)} off-topic questions; answered: {wrongly_answered}")
    print(f"wrongly refused {len(wrongly_refused)}/{len(pick('app'))} real questions: {wrongly_refused}")
    report["rows"] = rows
    out = ROOT / "data/evaluation/retrieval_benchmark.json"
    out.write_text(json.dumps(report, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
