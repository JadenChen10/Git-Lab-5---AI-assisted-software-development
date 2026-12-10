from fastapi.testclient import TestClient

from src.api import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_predict_endpoint(monkeypatch):
    monkeypatch.setattr(
        "src.api.generate_response",
        lambda text: {"response": "answer", "model": "test-model"},
    )

    response = client.post("/predict", json={"text": "A service issue"})

    assert response.status_code == 200
    assert response.json() == {"response": "answer", "model": "test-model"}


def test_predict_rejects_missing_or_empty_text():
    assert client.post("/predict", json={}).status_code == 422
    assert client.post("/predict", json={"text": ""}).status_code == 422


def test_metrics_endpoint(monkeypatch):
    monkeypatch.setattr(
        "src.api.get_metrics", lambda: {"request_count": 2, "average_latency": 0.1}
    )

    response = client.get("/metrics")

    assert response.status_code == 200
    assert response.json()["request_count"] == 2


def test_predict_rejects_whitespace_text():
    response = client.post("/predict", json={"text": "   "})

    assert response.status_code == 422


def test_predict_returns_500_when_inference_fails(monkeypatch):
    def broken(text):
        raise RuntimeError("model crashed")

    monkeypatch.setattr("src.api.generate_response", broken)

    response = client.post("/predict", json={"text": "A service issue"})

    assert response.status_code == 500
    assert response.json()["detail"] == "inference failed"


def test_predict_records_metrics(monkeypatch):
    from src import metrics

    monkeypatch.setattr(metrics, "_request_count", 0)
    monkeypatch.setattr(metrics, "_total_latency", 0.0)
    monkeypatch.setattr(
        "src.api.generate_response",
        lambda text: {"response": "answer", "model": "test-model"},
    )

    client.post("/predict", json={"text": "A service issue"})

    result = metrics.get_metrics()
    assert result["request_count"] == 1
    assert result["average_latency"] >= 0
