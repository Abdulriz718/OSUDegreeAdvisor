"""Score complete answers, through the same function the API streams from.

    python benchmarks/answer_benchmark.py

With an LLM configured in .env this grades the LLM's text; without one it grades
the catalog-text answers. Every check is mechanical:

  source     the right course or requirement is source [1]
  verdict    eligibility status matches the hand label
  facts      the answer contains the expected course numbers or values
  cited      the answer cites at least one real source
  grounded   every course number in the answer appears in its sources or the question
  refusal    off-topic questions get no sources

First run (catalog text, no LLM): 33/35. Two gaps were then fixed, so later
catalog-text scores are regression checks. LLM scores are still a fair first run.
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from app.core.config import ROOT, settings
from app.schemas import ChatRequest
from app.services.answers import stream_answer


def grade(item: dict) -> tuple[dict[str, bool], dict]:
    events = list(stream_answer(ChatRequest(message=item["question"])))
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
    return checks, {"id": item["id"], "mode": last["mode"], "first_token_ms": last["first_token_ms"],
                    "total_ms": last["total_ms"], "checks": checks, "answer": text}


def main() -> None:
    items = json.loads((HERE / "answer_questions.json").read_text(encoding="utf-8"))
    totals, rows = defaultdict(list), []
    for item in items:
        checks, row = grade(item)
        rows.append(row)
        for name, ok in checks.items():
            totals[name].append(ok)
        totals["ALL CHECKS"].append(all(checks.values()))
        if not all(checks.values()):
            print("FAIL", item["id"], item["question"], [n for n, ok in checks.items() if not ok])
    modes = {row["mode"] for row in rows}
    print(f"\nanswers written by: {settings.LLM_MODEL if 'llm' in modes else 'catalog text (no LLM)'}")
    for name, results in totals.items():
        print(f"{name:<11}{sum(results):>3}/{len(results)}  {sum(results) / len(results):.1%}")
    out = ROOT / "data/evaluation/answer_benchmark.json"
    out.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
