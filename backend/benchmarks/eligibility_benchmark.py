"""Score the prerequisite checker on courses held out while it was written.

    python benchmarks/eligibility_benchmark.py

The 40 courses in prereq_heldout_courses.json were chosen at random. Their
prerequisite text was not read until the parser was frozen; the expected answers
were then labelled by hand from OSU's wording, before the parser was run on them.

First run, frozen parser: 113/119 (95.0%), one false "eligible". The patterns
behind those misses were fixed afterwards, so later scores are regression checks,
not held-out results. Quote 95.0%.
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from app.services.prereqs import Student, check_eligibility, parse


def main() -> None:
    catalog = json.loads((HERE.parents[1] / "data/raw/osu_cse_catalog.json").read_text(encoding="utf-8"))
    text = {c["code"]: c["prereq_text"] for c in catalog}
    known = frozenset(text)
    cases = json.loads((HERE / "eligibility_cases.json").read_text(encoding="utf-8"))
    correct, false_yes, wrong_courses, confusion = 0, 0, set(), Counter()
    for case in cases:
        student = Student(set(case["completed"]), set(case["in_progress"]), case["major"])
        got = check_eligibility(parse(text[case["course"]], known), case["course"], student)
        confusion[case["expected"], got.status] += 1
        if got.status == case["expected"]:
            correct += 1
            continue
        wrong_courses.add(case["course"])
        false_yes += got.status == "eligible"
        print(f"WRONG {case['course']} done={case['completed']} expected={case['expected']} got={got}")
    courses = {c["course"] for c in cases}
    print(f"\n{correct}/{len(cases)} cases correct ({correct / len(cases):.1%})")
    print(f"{len(courses) - len(wrong_courses)}/{len(courses)} courses fully correct")
    print(f"wrongly told a student they were eligible: {false_yes}")
    print("expected -> got:", dict(confusion))


if __name__ == "__main__":
    main()
