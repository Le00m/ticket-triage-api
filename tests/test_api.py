from fastapi.testclient import TestClient

OOM_TICKET = {"title": "Pod OOM killed", "description": "Production deployment is down"}
CSS_TICKET = {"title": "Button CSS broken", "description": "How do I fix the theme layout?"}


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_classify_does_not_store(client: TestClient) -> None:
    response = client.post("/classify", json=OOM_TICKET)
    assert response.status_code == 200
    assert response.json()["area"] == "infra"
    assert client.get("/tickets").json() == []


def test_create_and_get_ticket(client: TestClient) -> None:
    created = client.post("/tickets", json=OOM_TICKET)
    assert created.status_code == 201
    body = created.json()
    assert body["area"] == "infra"
    assert body["priority"] == "high"
    assert "pod" in body["matched_keywords"]

    fetched = client.get(f"/tickets/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == body


def test_missing_ticket_is_404(client: TestClient) -> None:
    assert client.get("/tickets/999").status_code == 404


def test_validation_rejects_short_title(client: TestClient) -> None:
    assert client.post("/tickets", json={"title": "hi"}).status_code == 422


def test_list_filters(client: TestClient) -> None:
    client.post("/tickets", json=OOM_TICKET)
    client.post("/tickets", json=CSS_TICKET)

    assert len(client.get("/tickets").json()) == 2
    frontend = client.get("/tickets", params={"area": "frontend"}).json()
    assert [t["title"] for t in frontend] == [CSS_TICKET["title"]]
    low = client.get("/tickets", params={"priority": "low"}).json()
    assert [t["title"] for t in low] == [CSS_TICKET["title"]]
    assert client.get("/tickets", params={"area": "nope"}).status_code == 422


def test_pagination(client: TestClient) -> None:
    for i in range(3):
        client.post("/tickets", json={"title": f"Ticket number {i}"})
    page = client.get("/tickets", params={"limit": 2, "offset": 1}).json()
    assert [t["title"] for t in page] == ["Ticket number 1", "Ticket number 0"]


def test_stats(client: TestClient) -> None:
    client.post("/tickets", json=OOM_TICKET)
    client.post("/tickets", json=CSS_TICKET)
    stats = client.get("/stats").json()
    assert stats == {
        "total": 2,
        "by_area": {"infra": 1, "frontend": 1},
        "by_priority": {"high": 1, "low": 1},
    }
