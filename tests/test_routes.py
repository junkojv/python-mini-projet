from fastapi.testclient import TestClient

from api import main

API_KEY = "dev-secret-change-in-prod"

client = TestClient(main.app)


def setup_function():
    main.servers.clear()
    main.next_server_id = 1


def test_health_returns_ok():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_metrics_returns_cpu_percent():
    response = client.get("/metrics")

    assert response.status_code == 200
    assert "cpu_percent" in response.json()


def test_post_servers_without_key_returns_403():
    response = client.post(
        "/servers",
        json={"name": "api-prod", "host": "localhost", "port": 8000},
    )

    assert response.status_code == 403


def test_post_servers_with_valid_key_creates_server():
    response = client.post(
        "/servers",
        json={"name": "api-prod", "host": "localhost", "port": 8000},
        headers={"X-API-Key": API_KEY},
    )

    assert response.status_code == 201
    assert response.json()["status"] == "unknown"

    list_response = client.get("/servers")
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1


def test_get_existing_server_returns_server():
    created = client.post(
        "/servers",
        json={"name": "api-prod", "host": "localhost", "port": 8000},
        headers={"X-API-Key": API_KEY},
    )
    server_id = created.json()["id"]

    response = client.get(f"/servers/{server_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "api-prod"


def test_get_missing_server_returns_404():
    response = client.get("/servers/999")

    assert response.status_code == 404


def test_list_servers_filters_by_status():
    created = client.post(
        "/servers",
        json={"name": "api-prod", "host": "localhost", "port": 8000},
        headers={"X-API-Key": API_KEY},
    )
    server_id = created.json()["id"]
    main.servers[server_id].status = "UP"

    response = client.get("/servers?status=UP")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "UP"


def test_delete_server_removes_server():
    created = client.post(
        "/servers",
        json={"name": "api-prod", "host": "localhost", "port": 8000},
        headers={"X-API-Key": API_KEY},
    )
    server_id = created.json()["id"]

    response = client.delete(
        f"/servers/{server_id}",
        headers={"X-API-Key": API_KEY},
    )

    assert response.status_code == 204
    assert main.servers == {}


def test_delete_missing_server_returns_404():
    response = client.delete(
        "/servers/999",
        headers={"X-API-Key": API_KEY},
    )

    assert response.status_code == 404
