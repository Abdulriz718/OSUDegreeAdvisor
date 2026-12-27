"""Turn OSU prerequisite text into AND/OR rules and check a student against them.

OSU publishes prerequisites as prose, for example:

    Prereq: 2122, 2123, 2124 or 2231; and 2321, or 2111 and Math 2366; and
    enrollment in CSE major. Not open to students with credit for 5241.

Rules are plain dicts so they can be stored as JSON:

    {"all": [...]}  {"any": [...]}  {"course": "CSE 2221"}  {"other": "Grad standing"}

Anything the parser does not understand becomes an "other" condition. Those are
reported for the student to confirm, so a parsing gap can never produce a "yes".
"""
import re
from dataclasses import dataclass, field

COURSE = r"(?:(?P<subject>[A-Z][A-Za-z]+)\s+)?(?P<number>\d{4}(?:\.\d{2})?H?)\b"

TOKEN = re.compile(
    r"\s*(?:"
    r"(?P<or_above>or above\b)"
    r"|(?P<comma_and>,\s*and\b)"
    r"|(?P<or>,?\s*or\b)"
    r"|(?P<comma>,)"
    r"|(?P<and>and\b)"
    r"|(?P<other>"
    r"(?:enrollment|GE\b|permission|at least)[^;]*"      # runs to the end of the segment
    r"|(?:(?:soph|jr|sr|honors|grad(?:uate)?)(?:,? or |, | ))+standing(?: in [^,;]*)?"
    r"|(?:CSE |Math )?placement level [A-Z]\b"
    r"|equiv\w*\.?"
    r")"
    rf"|{COURSE}"
    r")",
    re.IGNORECASE,
)
HEADING = re.compile(r"^(prereq or concur|prereq|concur)(?:\s*\(([^)]*)\))?\s*:\s*", re.IGNORECASE)
MIN_GRADE = re.compile(r"\s*with an? (?:grade of )?([A-D][+-]?(?: or (?:above|better|higher))?)", re.IGNORECASE)
# Three-digit numbers are quarter-era courses, retired in 2012.
LEGACY = re.compile(r"\s*\(\d{3}(?:\.\d+)?\)|,? or (?:[A-Z][a-z]+ )?\d{3}(?:\.\d+)?\b(?!\.?\d)")


@dataclass
class Rules:
    prereq: dict | None = None
    concurrent: list[dict] = field(default_factory=list)  # {"rule": ..., "if_credit": code | None}
    excluded_courses: list[str] = field(default_factory=list)
    excluded_majors: str = ""
    notes: list[str] = field(default_factory=list)


class Unparsed(Exception):
    pass


# --- parsing -----------------------------------------------------------------

def parse(text: str, cse_courses: frozenset[str] = frozenset()) -> Rules:
    """cse_courses settles lists like "Stat 3301, 3541", where 3541 is really CSE 3541."""
    rules = Rules()
    for sentence in re.split(r"\.(?=\s|$)", LEGACY.sub("", text)):
        sentence = sentence.strip()
        heading = HEADING.match(sentence)
        body = sentence[heading.end():] if heading else sentence
        if body.lower().startswith("not open to"):
            _parse_exclusion(body, rules)
        elif heading and body:
            grade = MIN_GRADE.search(body)
            if grade:
                rules.notes.append(f"Minimum grade: {grade.group(1)}")
                body = MIN_GRADE.sub("", body)
            rule = _parse_clause(body, cse_courses)
            if heading.group(1).lower() == "prereq":
                rules.prereq = _join("all", [rules.prereq, rule]) if rules.prereq else rule
            else:
                condition = _courses_in(heading.group(2) or "")
                rules.concurrent.append({"rule": rule, "if_credit": condition[0] if condition else None})
    return rules


def _parse_clause(body: str, cse_courses: frozenset[str]) -> dict:
    """Semicolon-separated segments combine left to right: ((a; and b); or c)."""
    result = None
    for segment in body.split(";"):
        segment = segment.strip()
        lead = re.match(r"(and|or)\b\s*", segment, re.IGNORECASE)
        operator = "any" if lead and lead.group(1).lower() == "or" else "all"
        segment = segment[lead.end():] if lead else segment
        if not segment:
            continue
        try:
            node = _parse_segment(segment, cse_courses)
        except Unparsed:
            node = {"other": segment}
        result = _join(operator, [result, node]) if result else node
    return result or {"other": body}


def _parse_segment(segment: str, cse_courses: frozenset[str]) -> dict:
    """Inside a segment, ', and' binds loosest, then 'or', then a bare 'and'."""
    tokens, position, subject = [], 0, "CSE"
    segment = segment.strip()
    while position < len(segment):
        match = TOKEN.match(segment, position)
        if not match:
            raise Unparsed(segment)
        position = match.end()
        kind = match.lastgroup
        if match.group("number"):
            number = match.group("number").upper()
            if match.group("subject"):
                subject = match.group("subject").upper()
            elif f"CSE {number}" in cse_courses:
                subject = "CSE"
            tokens.append({"course": f"{subject} {number}"})
        elif kind == "or_above":
            if not tokens or "course" not in tokens[-1]:
                raise Unparsed(segment)
            tokens[-1] = {**tokens[-1], "or_above": True}
        elif kind == "other":
            text = match.group("other").strip()
            tokens.append({"other": "an equivalent course" if text.lower().startswith("equiv") else text})
        else:
            tokens.append(kind)

    # A bare comma means whatever the next written connective means ("a, b, or c").
    following = None
    for i in range(len(tokens) - 1, -1, -1):
        if tokens[i] == "comma":
            if following is None:
                raise Unparsed(segment)
            tokens[i] = "or" if following == "or" else "and"
        elif isinstance(tokens[i], str):
            following = tokens[i]

    def build(items: list, connectives: list[str]) -> dict:
        if not connectives:
            if len(items) != 1 or isinstance(items[0], str):
                raise Unparsed(segment)
            return items[0]
        groups, current = [], []
        for item in items:
            if item == connectives[0]:
                groups.append(current)
                current = []
            else:
                current.append(item)
        groups.append(current)
        return _join("any" if connectives[0] == "or" else "all", [build(g, connectives[1:]) for g in groups])

    return build(tokens, ["comma_and", "or", "and"])


def _join(operator: str, nodes: list[dict]) -> dict:
    flat = []
    for node in nodes:
        flat.extend(node[operator] if operator in node else [node])
    return flat[0] if len(flat) == 1 else {operator: flat}


def _parse_exclusion(body: str, rules: Rules) -> None:
    credit = re.search(r"with credit for (.*?)(?:,? or to |$)", body, re.IGNORECASE)
    if credit:
        rules.excluded_courses.extend(_courses_in(credit.group(1)))
    majors = re.search(r"enrolled in (?:an? )?(.*major\w*)|not open to ([^,;]*majors)", body, re.IGNORECASE)
    if majors:
        rules.excluded_majors = majors.group(1) or majors.group(2)


def _courses_in(text: str) -> list[str]:
    found, subject = [], "CSE"
    for match in re.finditer(COURSE, text):
        candidate = match.group("subject")
        subject = candidate.upper() if candidate else subject
        found.append(f"{subject} {match.group('number').upper()}")
    return found


# --- checking ----------------------------------------------------------------

@dataclass
class Student:
    completed: set[str] = field(default_factory=set)
    in_progress: set[str] = field(default_factory=set)
    major: str | None = None


@dataclass
class Verdict:
    status: str  # "eligible" | "conditional" | "not_eligible"
    missing: list[str] = field(default_factory=list)     # requirements not met
    blocked: list[str] = field(default_factory=list)     # reasons no extra course would help
    conditions: list[str] = field(default_factory=list)


def _same_course(a: str, b: str) -> bool:
    """MATH 1161 matches MATH 1161.01, and honors sections count, but .01 is not .02."""
    a, b = a.rstrip("H"), b.rstrip("H")
    return a == b or (a.split(".")[0] == b.split(".")[0] and ("." in a) != ("." in b))


def _has(courses: set[str], code: str) -> bool:
    return any(_same_course(code, c) for c in courses)


def _is_above(taken: str, minimum: str) -> bool:
    (subject, number), (min_subject, min_number) = taken.split(), minimum.split()
    return subject == min_subject and number[:4] > min_number[:4]


def _mentions_major(text: str, major: str) -> bool:
    names = {"Data Analytics": ["Data Analytics", "DA"]}.get(major, [major])
    return any(re.search(rf"\b{re.escape(n)}\b", text) for n in names)


def _check(node: dict, courses: set[str], major: str | None) -> bool | None:
    """True, False, or None when it depends on something we cannot know."""
    if "course" in node:
        return _has(courses, node["course"]) or bool(
            node.get("or_above") and any(_is_above(c, node["course"]) for c in courses))
    if "other" in node:
        text = node["other"].lower()
        if text.startswith("grad"):
            return False  # this advisor is for undergraduates
        if text.startswith("enrollment") and major:
            return _mentions_major(node["other"], major) or (None if "permission" in text else False)
        return None
    results = [_check(child, courses, major) for child in node.get("all") or node["any"]]
    decisive = "any" in node
    if decisive in results:
        return decisive
    return None if None in results else not decisive


def describe(node: dict, nested: bool = False) -> str:
    if "course" in node:
        return node["course"] + (" or above" if node.get("or_above") else "")
    if "other" in node:
        return node["other"]
    parts = [describe(child, True) for child in node.get("all") or node["any"]]
    text = (" and " if "all" in node else " or ").join(parts)
    return f"({text})" if nested else text


def _split_gaps(node: dict, courses: set[str], major: str | None) -> tuple[list[str], list[str]]:
    """What is definitely missing, and what the student has to confirm."""
    state = _check(node, courses, major)
    if state is True:
        return [], []
    if "all" in node:
        missing, conditions = [], []
        for child in node["all"]:
            m, c = _split_gaps(child, courses, major)
            missing += m
            conditions += c
        return missing, conditions
    if "any" in node:
        open_options = [
            child for child in node["any"]
            if (_check(child, courses, major) is None if state is None
                else not child.get("other", "").lower().startswith("grad"))
        ]
        if len(open_options) == 1:
            return _split_gaps(open_options[0], courses, major)
        text = describe({"any": open_options} if open_options else node)
    else:
        text = describe(node)
    return ([], [text]) if state is None else ([text], [])


def check_eligibility(rules: Rules, code: str, student: Student) -> Verdict:
    missing, blocked, conditions = [], [], []
    if _has(student.completed, code):
        blocked.append(f"you already have credit for {code}")
    for taken in rules.excluded_courses:
        if _has(student.completed, taken):
            blocked.append(f"it is not open to students with credit for {taken}")
    if rules.excluded_majors:
        if not student.major:
            conditions.append(f"not open to: {rules.excluded_majors}")
        elif _mentions_major(rules.excluded_majors, student.major):
            blocked.append(f"it is not open to {student.major} majors")
    if rules.prereq:
        m, c = _split_gaps(rules.prereq, student.completed, student.major)
        missing += m
        conditions += c
    for item in rules.concurrent:
        if item["if_credit"] and not _has(student.completed, item["if_credit"]):
            continue
        m, c = _split_gaps(item["rule"], student.completed | student.in_progress, student.major)
        conditions += [f"take at the same time, or already have: {text}" for text in m] + c
    status = "not_eligible" if missing or blocked else "conditional" if conditions else "eligible"
    return Verdict(status, missing, blocked, conditions + rules.notes)
