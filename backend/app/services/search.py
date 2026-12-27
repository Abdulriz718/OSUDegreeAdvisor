"""Course search: exact course-number lookup, then pgvector similarity with filters.

Fusing in full-text or BM25 ranks was tried and dropped: on the development
questions it never beat vectors alone. See benchmarks/README.md.
"""
import re
from dataclasses import dataclass
from functools import lru_cache

from app.core.config import settings
from app.db import pool
from app.services.embeddings import embed_query

SEARCH_SQL = """
SELECT kind, code, title, content, url, meta,
       1 - (embedding <=> %(vector)s::vector) AS similarity
FROM documents
WHERE kind = %(kind)s
  AND (%(min_level)s::int IS NULL OR level >= %(min_level)s)
  AND (%(max_level)s::int IS NULL OR level <= %(max_level)s)
  AND (%(codes)s::text[] IS NULL OR code = ANY(%(codes)s))
ORDER BY embedding <=> %(vector)s::vector, code
LIMIT %(limit)s
"""


@dataclass
class Document:
    kind: str
    code: str
    title: str
    content: str
    url: str
    meta: dict
    similarity: float = 1.0


@dataclass
class Filters:
    min_level: int | None = None
    max_level: int | None = None
    specialization: str | None = None


def search(text: str, kind: str, limit: int, filters: Filters = Filters()) -> list[Document]:
    codes = None
    if kind == "course" and filters.specialization:
        codes = specializations().get(filters.specialization, [])
    params = {
        "vector": embed_query(text), "kind": kind, "limit": limit, "codes": codes,
        "min_level": filters.min_level if kind == "course" else None,
        "max_level": filters.max_level if kind == "course" else None,
    }
    with pool().connection() as conn:
        return [Document(**row) for row in conn.execute(SEARCH_SQL, params).fetchall()]


def relevant(documents: list[Document]) -> list[Document]:
    """All results, or none if even the closest one is about something else."""
    best = max((d.similarity for d in documents), default=0.0)
    return documents if best >= settings.MIN_SIMILARITY else []


def get_courses(codes: list[str] | None = None) -> list[Document]:
    sql = "SELECT kind, code, title, content, url, meta FROM documents WHERE kind = 'course'"
    with pool().connection() as conn:
        if codes is None:
            return [Document(**r) for r in conn.execute(sql + " ORDER BY code").fetchall()]
        found = {r["code"]: Document(**r) for r in conn.execute(sql + " AND code = ANY(%s)", (codes,)).fetchall()}
    return [found[c] for c in codes if c in found]


@lru_cache(maxsize=1)
def known_courses() -> frozenset[str]:
    return frozenset(c.code for c in get_courses())


@lru_cache(maxsize=1)
def specializations() -> dict[str, list[str]]:
    with pool().connection() as conn:
        rows = conn.execute("SELECT meta FROM documents WHERE kind = 'degree'").fetchall()
    return {r["meta"]["specialization"]: r["meta"]["courses"] for r in rows if r["meta"]["specialization"]}


@dataclass
class Mention:
    code: str
    position: int


def find_courses(text: str) -> list[Mention]:
    """Course numbers in a question. A bare "3902" counts only if CSE offers it."""
    mentions, subject, last_end = [], None, 0
    pattern = r"(?:\b(cse|math|stat|ece|engr|philos|physics|gened)\s*)?(?<!\d)(\d{4}(?:\.\d{2})?h?)(?![\d])"
    for match in re.finditer(pattern, text, re.IGNORECASE):
        if match.group(1):
            subject = match.group(1).upper()
        elif len(text[last_end:match.start()].split()) > 2:
            subject = None  # "Math 1151 and 2568" carries the subject; a far-away number does not
        number, last_end = match.group(2).upper(), match.end()
        code = f"CSE {number}"
        if match.group(1) or (subject and code not in known_courses()):
            code = f"{subject} {number}"
        elif code not in known_courses():
            continue
        if code not in [m.code for m in mentions]:
            mentions.append(Mention(code, match.start()))
    return mentions
