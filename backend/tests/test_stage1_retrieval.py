import pytest
from starlette.testclient import TestClient

from app.main import app
from app.db.session import SessionLocal
from app.models.course import CourseDocumentChunk
from app.services.retrieval import retrieval_service
from app.services.rag import rag_service
from app.schemas.chat import ChatRequest


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


def test_database_populated(db):
    """Verify that course chunks and degree checklists are properly indexed."""
    count = db.query(CourseDocumentChunk).count()
    assert count >= 50, f"Expected at least 50 chunks, found {count}"

    # Verify presence of both course catalog and degree checklist sources
    catalog_count = db.query(CourseDocumentChunk).filter(
        CourseDocumentChunk.source_type == "course_catalog"
    ).count()
    checklist_count = db.query(CourseDocumentChunk).filter(
        CourseDocumentChunk.source_type == "degree_checklist"
    ).count()

    assert catalog_count > 0, "No course catalog chunks found"
    assert checklist_count > 0, "No degree checklist chunks found"


def test_prerequisite_lookup_cse3902():
    """Verify structured prerequisite resolution for CSE 3902."""
    prereqs = retrieval_service.get_prerequisites_for_course("CSE 3902")
    assert prereqs is not None
    assert "CSE 3902" in prereqs["course_code"]
    assert any("2231" in p for p in prereqs["prerequisites"])
    assert any("2321" in p for p in prereqs["prerequisites"])


def test_hybrid_search_cse3902():
    """Verify hybrid search on 'what do I need before I can take CSE 3902'."""
    scored_chunks = retrieval_service.search("what do I need before I can take CSE 3902", top_k=3)
    assert len(scored_chunks) > 0

    top_chunk, score = scored_chunks[0]
    assert "3902" in (top_chunk.course_code or top_chunk.title)

    citations = retrieval_service.chunks_to_citations(scored_chunks)
    assert len(citations) > 0
    assert any("3902" in c.title or (c.course_code and "3902" in c.course_code) for c in citations)


def test_ai_specialization_query():
    """Verify retrieval for AI specialization electives."""
    scored_chunks = retrieval_service.search("which electives count toward the AI specialization", top_k=3)
    assert len(scored_chunks) > 0

    # Ensure AI-related checklist or courses are retrieved in top results
    chunk_titles = [c.title for c, _ in scored_chunks]
    assert any("Artificial Intelligence" in title or "AI" in title or "3521" in title for title in chunk_titles)


def test_rag_chat_endpoint_cse3902(client):
    """Test full /api/v1/chat endpoint answering prerequisite questions with citations."""
    payload = {"message": "what do I need before I can take CSE 3902"}
    response = client.post("/api/v1/chat", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert "answer" in data
    assert "citations" in data
    assert len(data["citations"]) > 0

    answer = data["answer"]
    assert "CSE 2231" in answer
    assert "CSE 2321" in answer


def test_rag_chat_endpoint_ai_electives(client):
    """Test full /api/v1/chat endpoint for AI track electives."""
    payload = {"message": "which electives count toward the AI specialization"}
    response = client.post("/api/v1/chat", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert "answer" in data
    assert len(data["citations"]) > 0
    # Must cite degree checklist or course catalog
    source_types = [c["source_type"] for c in data["citations"]]
    assert "degree_checklist" in source_types or "course_catalog" in source_types


def test_courses_api_filter_by_level(client):
    """Test /api/v1/courses filtering courses by level 2000."""
    response = client.get("/api/v1/courses?level=2000")
    assert response.status_code == 200

    data = response.json()
    assert data["total"] > 0
    for course in data["items"]:
        num = int(course["code"].split()[1])
        assert 2000 <= num < 3000
