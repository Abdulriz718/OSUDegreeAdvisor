import pytest

from app.services.prereqs import Student, check_eligibility, describe, parse


def status(text, completed, major="CSE", in_progress=(), code="CSE 9999"):
    return check_eligibility(parse(text), code, Student(set(completed), set(in_progress), major)).status


@pytest.mark.parametrize("text, expected", [
    ("Prereq: 2122, 2123, or 2231.", "CSE 2122 or CSE 2123 or CSE 2231"),
    ("Prereq: 2321, or 2111 and Math 2366.", "CSE 2321 or (CSE 2111 and MATH 2366)"),
    ("Prereq: 3901 (560), 3902, or 3903, and 3341 (655).", "(CSE 3901 or CSE 3902 or CSE 3903) and CSE 3341"),
    ("Prereq: 2421; or 3430; or 2451 and ECE 2560.", "CSE 2421 or CSE 3430 or (CSE 2451 and ECE 2560)"),
    ("Prereq: 2231; and 2321; or Grad standing.", "(CSE 2231 and CSE 2321) or Grad standing"),
    ("Prereq: Math 1130 or above.", "MATH 1130 or above"),
])
def test_and_or_structure(text, expected):
    assert describe(parse(text).prereq) == expected


def test_unparsed_text_never_becomes_a_yes():
    assert status("Prereq: a signed note from the dean of 2231.", ["CSE 2231"]) == "conditional"


def test_catalog_settles_ambiguous_subjects():
    rule = parse("Prereq: Stat 3301, 3541.".replace(", 3541", ", or 3541"), frozenset({"CSE 3541"})).prereq
    assert describe(rule) == "STAT 3301 or CSE 3541"


def test_concurrent_course_can_be_in_progress():
    text = "Prereq: 2221 with a C- or above. Concur: 2321."
    assert status(text, ["CSE 2221"]) == "conditional"
    assert status(text, ["CSE 2221"], in_progress=["CSE 2321"]) == "eligible"
    assert status(text, [], in_progress=["CSE 2221", "CSE 2321"]) == "not_eligible"


def test_exclusions_and_majors():
    text = "Prereq: 2231; and enrollment in CSE or CIS major. Not open to students with credit for 5331."
    assert status(text, ["CSE 2231"]) == "eligible"
    assert status(text, ["CSE 2231", "CSE 5331"]) == "not_eligible"
    assert status(text, ["CSE 2231"], major="Math") == "not_eligible"
    assert status(text, ["CSE 2231"], major=None) == "conditional"


def test_already_taken():
    assert status("Prereq: 2221.", ["CSE 2221", "CSE 2231"], code="CSE 2231") == "not_eligible"
