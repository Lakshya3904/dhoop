import pytest
from fastapi.testclient import TestClient

from cloud.proxy import create_app, MAX_BODY


ORIGIN = "http://localhost:8000"


@pytest.fixture
def gateway(tmp_path):
    calls = []

    def forward(method, path, body):
        calls.append((method, path, body))

        status = 201 if method == "POST" else 200

        return status, b'{"status":"ok"}'

    (tmp_path / "index.html").write_text(
        "<html>Dhoop</html>"
    )

    app = create_app(forward=forward, dist=tmp_path)

    with TestClient(app, base_url=ORIGIN) as client:
        yield client, calls


def test_frontend_served(gateway):
    client, calls = gateway

    response = client.get("/")

    assert response.status_code == 200
    assert "Dhoop" in response.text
    assert not calls


def test_allowed_get(gateway):
    client, calls = gateway

    response = client.get("/api/health")

    assert response.status_code == 200
    assert calls == [("GET", "/api/health", b"")]


def test_allowed_post(gateway):
    client, calls = gateway

    response = client.post(
        "/api/plans",
        json={"example": True},
        headers={"Origin": ORIGIN}
    )

    assert response.status_code == 201
    assert len(calls) == 1


def test_unknown_route_rejected(gateway):
    client, calls = gateway

    assert client.get("/api/admin").status_code == 404
    assert not calls


def test_external_origin_rejected(gateway):
    client, calls = gateway

    response = client.post(
        "/api/plans",
        json={},
        headers={"Origin": "https://example.com"}
    )

    assert response.status_code == 403
    assert not calls


def test_cross_site_get_rejected(gateway):
    client, calls = gateway

    response = client.get(
        "/api/health",
        headers={"Sec-Fetch-Site": "cross-site"}
    )

    assert response.status_code == 403
    assert not calls


def test_missing_origin_rejected(gateway):
    client, calls = gateway

    assert client.post("/api/plans", json={}).status_code == 403
    assert not calls


def test_untrusted_host_rejected(gateway):
    client, calls = gateway

    response = client.get(
        "/api/health",
        headers={"Host": "example.com"}
    )

    assert response.status_code == 400
    assert not calls


def test_oversized_request_rejected(gateway):
    client, calls = gateway

    response = client.post(
        "/api/plans",
        content=b"x" * (MAX_BODY + 1),
        headers={
            "Origin": ORIGIN,
            "Content-Type": "application/json"
        }
    )

    assert response.status_code == 413
    assert not calls


def test_query_parameters_rejected(gateway):
    client, calls = gateway

    response = client.get("/api/health?unexpected=true")

    assert response.status_code == 400
    assert not calls


def test_non_json_rejected(gateway):
    client, calls = gateway

    response = client.post(
        "/api/plans",
        content="example",
        headers={
            "Origin": ORIGIN,
            "Content-Type": "text/plain"
        }
    )

    assert response.status_code == 415
    assert not calls
