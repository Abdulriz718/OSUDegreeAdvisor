"""The project's original retrieval, kept only so the benchmark can compare against it.

Copied from the first commit (services/embeddings.py, retrieval.py, ingestion.py):
hashed bag-of-words "embeddings" plus fixed score boosts, scanned in Python.
"""
import hashlib
import math
import re

DIMENSION = 1536


def hash_embedding(text: str) -> list[float]:
    vector = [0.0] * DIMENSION
    cleaned = text.lower().strip()
    for token in cleaned.split():
        h = int(hashlib.sha256(token.encode("utf-8")).hexdigest(), 16)
        vector[h % DIMENSION] += 1.0 + (0.05 * (h % 10))
    for i in range(len(cleaned) - 2):
        h = int(hashlib.md5(cleaned[i:i + 3].encode("utf-8")).hexdigest(), 16)
        vector[h % DIMENSION] += 0.5
    norm = math.sqrt(sum(v * v for v in vector))
    return [v / norm for v in vector] if norm else vector


class BaselineV0:
    def __init__(self, catalog: list[dict]):
        self.chunks = []
        for c in catalog:
            code, title, prereq = c["code"], c["title"], c["prereq_text"]
            overview = (
                f"Course: {code} - {title}\nCredit Hours: {c['credit_hours']}\n"
                f"Typically Offered: {', '.join(c['terms_listed'])}\n"
                f"Applicable Tracks/Specializations: Elective\nDescription: {c['description']}"
            )
            rules = (
                f"Prerequisites for {code} ({title}):\nRequired Prerequisite Courses: {prereq}\n"
                f"Detailed List: {prereq or 'None'}\n"
                "Major Enrollment Requirement: Enrollment in CSE, CIS, or approved engineering major.\n"
                f"Description Context: {c['description']}"
            )
            for kind, text in (("overview", overview), ("prerequisites", rules)):
                self.chunks.append((code, kind, text.upper(), hash_embedding(text)))

    def __call__(self, query: str) -> list[str]:
        vector = [(i, v) for i, v in enumerate(hash_embedding(query)) if v]
        codes = {f"{d.upper()} {n.upper()}" for d, n in
                 re.findall(r"\b(cse|math|stat|engr)\s*(\d{4}[a-z]?)\b", query, re.IGNORECASE)}
        scored = []
        for code, kind, text, embedding in self.chunks:
            score = sum(v * embedding[i] for i, v in vector)
            for wanted in codes:
                score += 0.35 if code == wanted else 0.15 if wanted in text else 0
            if kind == "prerequisites" and "prereq" in query.lower():
                score += 0.20
            scored.append((score, code))
        scored.sort(key=lambda item: -item[0])
        return list(dict.fromkeys(code for _, code in scored))
