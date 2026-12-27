"""Load the course catalog and degree requirements into Postgres."""
import json
from urllib.parse import quote

from psycopg.types.json import Jsonb

from app.core.config import ROOT
from app.db import pool
from app.services.embeddings import embed_documents
from app.services.prereqs import describe, parse

RAW = ROOT / "data" / "raw"


def course_url(code: str) -> str:
    return f"https://classes.osu.edu/#/?q={quote(code.lower())}&client=class-search-ui&campus=col&p=1"


def build_documents() -> list[dict]:
    catalog = json.loads((RAW / "osu_cse_catalog.json").read_text(encoding="utf-8"))
    degree = json.loads((RAW / "bs_cse_requirements.json").read_text(encoding="utf-8"))["documents"]
    known = frozenset(c["code"] for c in catalog)

    documents = []
    for c in catalog:
        rules = parse(c["prereq_text"], known)
        documents.append({
            "kind": "course",
            "code": c["code"],
            "level": int(c["code"].split()[1][:4]),
            "title": c["title"],
            "content": c["description"],
            "url": course_url(c["code"]),
            "meta": {
                "credit_hours": c["credit_hours"],
                "prereq_text": c["prereq_text"],
                "prereq_rule": describe(rules.prereq) if rules.prereq else None,
                "terms_listed": c["terms_listed"],
            },
        })
    for d in degree:
        documents.append({
            "kind": "degree", "code": d["slug"], "level": None, "title": d["title"],
            "content": d["content"], "url": d["url"],
            "meta": {"courses": d["courses"], "specialization": d["specialization"]},
        })
    return documents


def ingest() -> dict[str, int]:
    documents = build_documents()
    vectors = embed_documents([f"{d['title']}. {d['content']}" for d in documents])
    with pool().connection() as conn, conn.transaction():
        conn.execute("DELETE FROM documents")
        for d, vector in zip(documents, vectors):
            conn.execute(
                """INSERT INTO documents (kind, code, level, title, content, url, meta, embedding)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                (d["kind"], d["code"], d["level"], d["title"], d["content"], d["url"], Jsonb(d["meta"]), vector),
            )
    return {kind: sum(d["kind"] == kind for d in documents) for kind in ("course", "degree")}
