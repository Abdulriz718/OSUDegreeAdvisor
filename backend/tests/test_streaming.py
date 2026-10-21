from starlette.testclient import TestClient
from app.main import app

def test_chat_streaming_endpoint():
    """Verify that POST /api/v1/chat/stream returns valid Server-Sent Events."""
    client = TestClient(app)
    payload = {"message": "what do I need before I can take CSE 3902"}
    
    response = client.post("/api/v1/chat/stream", json=payload)
    assert response.status_code == 200
    assert "text/event-stream" in response.headers.get("content-type", "")

    # Inspect event stream chunks
    text_content = response.text
    assert "data: " in text_content
    assert '"type": "token"' in text_content
    assert '"type": "citations"' in text_content
    assert "CSE 2231" in text_content
