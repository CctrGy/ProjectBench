import base64
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from projectbench.api import create_app
from projectbench.config import Settings


def test_api_flow_and_openapi(client, project_root):
    assert client.get("/api/v1/health").json()["ok"]
    schema = client.get("/openapi.json")
    assert schema.status_code == 200 and "/api/v1/movements" in schema.json()["paths"]
    assert client.get("/").status_code == 200
    project = client.post(
        "/api/v1/projects",
        json={"name": "ProjectBench", "root_path": str(project_root), "version": {"a": 0, "b": 1, "c": 0}},
    )
    assert project.status_code == 201
    variant = client.post("/api/v1/variants", json={"name": "Placa", "specs": {"wifi": True, "voltage": 3.3}})
    assert variant.status_code == 201
    location = client.post("/api/v1/locations", json={"name": "Cajón"})
    payload = {
        "variant_id": variant.json()["id"],
        "quantity": 3,
        "kind": "entry",
        "destination": {"location_id": location.json()["id"]},
        "reason": "Alta inicial",
    }
    assert client.post("/api/v1/movements", json=payload).status_code == 422
    operation_key = uuid.uuid4().hex
    response = client.post("/api/v1/movements", json=payload, headers={"Idempotency-Key": operation_key})
    assert response.status_code == 201
    assert (
        client.post("/api/v1/movements", json=payload, headers={"Idempotency-Key": operation_key}).json()[
            "id"
        ]
        == response.json()["id"]
    )
    assert client.get("/api/v1/balances").json()[0]["quantity"] == 3
    assert client.get("/api/v1/exports/variants.csv").status_code == 200
    exported = client.get("/api/v1/exports/catalog.json")
    assert exported.status_code == 200 and len(exported.json()["variants"]) == 1


def test_invalid_types_and_conflicting_updates_are_errors(client, project_root):
    response = client.post(
        "/api/v1/projects",
        json={"name": "Test", "root_path": str(project_root), "version": {"a": True, "b": 0, "c": 0}},
    )
    assert response.status_code == 422
    project = client.post("/api/v1/projects", json={"name": "Test", "root_path": str(project_root)}).json()
    response = client.patch(
        "/api/v1/projects/" + project["id"], json={"expected_revision": 1, "name": "Actualizado"}
    )
    assert response.status_code == 200
    assert (
        client.patch(
            "/api/v1/projects/" + project["id"], json={"expected_revision": 1, "name": "Antiguo"}
        ).status_code
        == 409
    )
    assert client.post("/api/v1/variants", json={"name": "No prices", "purchase_price": 5}).status_code == 422


def test_authentication_hosts_and_origin(tmp_path):
    settings = Settings(Path(tmp_path) / "auth", password="only-for-test", allowed_hosts=("testserver",))
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/v1/health").status_code == 401
        client.headers["Authorization"] = "Basic " + base64.b64encode(b"taller:only-for-test").decode()
        assert client.get("/api/v1/health").status_code == 200
        assert (
            client.post(
                "/api/v1/locations", json={"name": "x"}, headers={"Origin": "http://foreign.invalid"}
            ).status_code
            == 403
        )
        assert client.get("/api/v1/health", headers={"Host": "foreign.invalid"}).status_code == 400
    disabled = Settings(Path(tmp_path) / "disabled", allowed_hosts=("testserver",))
    with TestClient(create_app(disabled)) as client:
        assert client.get("/api/v1/health").status_code == 403


def test_localhost_access_and_web_protocol(tmp_path):
    settings = Settings(Path(tmp_path) / "local", allowed_hosts=("testserver",))
    with TestClient(create_app(settings), client=("127.0.0.1", 50000)) as client:
        assert client.get("/api/v1/health").status_code == 200
        payload = {"client_id": "test-browser", "tab_id": "tab", "viewport": {"width": 390, "height": 844}}
        response = client.post("/api/prototype/hello", json=payload)
        assert response.status_code == 200 and response.json()["layout"] == "compact"
        assert (
            client.post("/api/prototype/version", json={"version": {"a": 255, "b": 0, "c": 255}}).status_code
            == 409
        )
        assert (
            client.post("/api/prototype/version", json={"version": {"a": 256, "b": 0, "c": 0}}).status_code
            == 422
        )
