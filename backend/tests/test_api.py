"""Integration test nhẹ cho các endpoint FastAPI dùng FakeBot."""

from app.service import chatbot_service


class FakeBot:
    def chat(self, question, options=None, lang="auto"):
        mode = "mc" if options else "qa"
        resolved_lang = "en" if lang == "auto" else lang
        ans = f"A. {options[0]}" if options else "Endosperm"
        return {
            "mode": mode,
            "question": question,
            "lang": resolved_lang,
            "answer": ans,
            "explanation": "Endosperm is the tissue produced inside seeds that provides nutrition.",
            "refused": False,
            "message": None,
            "verified": True,
            "n_loops": 1,
            "support": [
                {
                    "support_id": "Sciq_0001",
                    "text": "Endosperm provides food for the developing embryo.",
                    "score": 0.92,
                }
            ],
            "trace": [
                {
                    "iteration": 1,
                    "query": question,
                    "label": "entailment",
                    "answer": "A" if options else "Endosperm",
                }
            ],
            "latency_s": 0.123,
            "tokens": {"input_tokens": 120, "output_tokens": 25},
        }


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "idle"
    assert "model" in body


def test_chat_before_ready_returns_503(client):
    resp = client.post("/api/chat", json={"question": "What is endosperm?"})
    assert resp.status_code == 503


def test_chat_qa_and_history(client):
    chatbot_service.set_bot(FakeBot())

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ready"

    resp = client.post("/api/chat", json={"question": "What is endosperm?", "lang": "en"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "qa"
    assert data["answer"] == "Endosperm"
    assert data["verified"] is True
    assert data["refused"] is False
    assert data["session_id"]

    hist = client.get(f"/api/history/{data['session_id']}")
    assert hist.status_code == 200
    items = hist.json()
    assert len(items) == 1
    assert items[0]["question"] == "What is endosperm?"
    assert items[0]["answer"] == "Endosperm"
    assert items[0]["support_ids"] == ["Sciq_0001"]


def test_chat_mc_requires_four_options(client):
    chatbot_service.set_bot(FakeBot())
    resp = client.post(
        "/api/chat",
        json={
            "question": "Pick one",
            "options": ["A", "B", "C"],
        },
    )
    assert resp.status_code == 422
