import json
import time
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

FIXTURE = Path(__file__).parent / "fixtures" / "sample.pdf"


def parse_sse(text: str) -> list[tuple[str, Any]]:
    events: list[tuple[str, Any]] = []
    for block in text.split("\n\n"):
        event = "message"
        data = ""
        for line in block.splitlines():
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:"):
                data += line[5:].strip()
        if data:
            events.append((event, json.loads(data)))
    return events


def test_health(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_session_crud(client: TestClient) -> None:
    created = client.post("/api/sessions", json={"title": "Test session"})
    assert created.status_code == 201
    session_id = created.json()["id"]

    sessions = client.get("/api/sessions").json()
    assert any(session["id"] == session_id for session in sessions)

    messages = client.get(f"/api/sessions/{session_id}/messages")
    assert messages.status_code == 200
    assert messages.json() == []

    deleted = client.delete(f"/api/sessions/{session_id}")
    assert deleted.status_code == 204


def test_upload_and_chat(client: TestClient) -> None:
    with FIXTURE.open("rb") as file:
        response = client.post(
            "/api/documents/upload",
            files={"file": (FIXTURE.name, file, "application/pdf")},
        )
    assert response.status_code == 201
    document_id = response.json()["id"]

    document: dict[str, Any] = {"status": "uploaded", "chunk_count": 0}
    for _ in range(20):
        documents = client.get("/api/documents").json()
        document = next(item for item in documents if item["id"] == document_id)
        if document["status"] in {"ready", "error"}:
            break
        time.sleep(0.1)

    assert document["status"] == "ready"
    assert document["chunk_count"] > 0

    response = client.post(
        "/api/chat",
        json={"message": "Công thức tính Gross Sales là gì?"},
    )
    assert response.status_code == 200
    events = parse_sse(response.text)

    tokens = "".join(data["text"] for event, data in events if event == "token")
    citations = next(data for event, data in events if event == "citations")
    assert tokens.strip()
    assert citations
    assert any(event == "done" for event, _ in events)

    # Câu hỏi về công thức phải trả đúng 3 nhóm thông tin.
    assert "Công thức như sau:" in tokens
    assert "table (bảng)" in tokens
    assert "formula (công thức)" in tokens
    assert "conditions (điều kiện)" in tokens
    assert "Bảng: sale_order" in tokens
    assert "Cột: sale_order.id" in tokens
    assert "SUM(sale_order_line.price_subtotal)" in tokens
