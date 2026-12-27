"""Score complete answers, through the same function the API streams from.

    python benchmarks/answer_benchmark.py              # about 3 minutes with an LLM
    python benchmarks/answer_benchmark.py --pause 0    # no waiting, for paid keys

With an LLM configured in .env this grades the LLM's text; without one it grades
the catalog-text answers. It pauses between questions to stay under free-tier
limits, and asks again only if it was rate limited. Any other failure, such as a
timeout, is what a student would see, so it is counted as a fallback and left out
of the LLM's score. Every check is mechanical:

  source     the right course or requirement is source [1]
  verdict    eligibility status matches the hand label
  facts      the answer contains the expected course numbers or values
  cited      the answer cites at least one real source
  grounded   every course number in the answer appears in its sources or the question
  refusal    off-topic questions get no sources

First run (catalog text, no LLM): 33/35. Two gaps were then fixed, so later
catalog-text scores are regression checks. First LLM run, gemini-3.5-flash-lite: 28/33,
before the app could read citations like "[1, 2]".
"""
import argparse
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from app.core.config import ROOT, settings
from app.schemas import ChatRequest
from app.services.answers import stream_answer


RATE_LIMIT_WAITS = (20, 60)  # seconds; free tiers count requests per minute


def ask(question: str) -> list[dict]:
    for wait in (*RATE_LIMIT_WAITS, None):
        events = list(stream_answer(ChatRequest(message=question)))
        if events[-1]["llm_error"] != "RateLimitError" or wait is None:
            return events
        time.sleep(wait)


def grade(item: dict) -> tuple[dict[str, bool], dict]:
    events = ask(item["question"])
    first, last = events[0], events[-1]
    text = "".join(e["content"] for e in events if e["type"] == "token")
    sources = first["sources"]
    if item["type"] == "refusal":
        checks = {"refusal": not sources}
    else:
        numbers = set(re.findall(r"\b\d{4}\b", text))
        allowed = item["question"] + " ".join(s["title"] + s["snippet"] for s in sources)
        checks = {
            "source": bool(sources) and sources[0]["code"] == item["first_source"],
            "cited": bool(last["cited"]),
            "grounded": all(n in allowed for n in numbers),
        }
        if item["type"] == "eligibility":
            checks["verdict"] = bool(first["eligibility"]) and first["eligibility"]["status"] == item["status"]
        else:
            checks["facts"] = all(value in text for value in item["must_mention"])
    return checks, {"id": item["id"], "mode": last["mode"], "llm_error": last["llm_error"],
                    "first_token_ms": last["first_token_ms"], "total_ms": last["total_ms"], "checks": checks, "answer": text}


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--pause", type=float, default=5.0, help="seconds between LLM questions")
    pause = args.parse_args().pause

    items = json.loads((HERE / "answer_questions.json").read_text(encoding="utf-8"))
    totals, rows, fallbacks = defaultdict(list), [], Counter()
    for item in items:
        checks, row = grade(item)
        rows.append(row)
        if row["llm_error"]:
            fallbacks[row["llm_error"]] += 1
        else:
            for name, ok in checks.items():
                totals[name].append(ok)
            totals["ALL CHECKS"].append(all(checks.values()))
            if not all(checks.values()):
                print("FAIL", item["id"], item["question"], [n for n, ok in checks.items() if not ok])
        if settings.llm_enabled and item["type"] != "refusal":
            time.sleep(pause)

    if settings.llm_enabled:
        written = sum(row["mode"] == "llm" for row in rows)
        print(f"\n{settings.LLM_MODEL} wrote {written} of {written + fallbacks.total()} answers; "
              f"fell back to catalog text: {dict(fallbacks) or 0}")
    else:
        print("\nanswers are catalog text (no LLM configured)")
    for name, results in totals.items():
        print(f"{name:<11}{sum(results):>3}/{len(results)}  {sum(results) / len(results):.1%}")
    out = ROOT / "data/evaluation/answer_benchmark.json"
    out.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
