def test_web_assets_and_protected_versions(client, project_root):
    page = client.get("/")
    assert page.status_code == 200 and "optionsDialog" in page.text
    assert client.get("/assets/app.js").status_code == 200
    assert client.get("/assets/app.css").status_code == 200
    assert client.get("/api/v1/health").json()["application_version"] == "0.1.1"
    project = client.post(
        "/api/v1/projects", json={"name": "Version test", "root_path": str(project_root)}
    ).json()
    direct = client.patch(
        "/api/v1/projects/" + project["id"],
        json={"expected_revision": 1, "version": {"a": 0, "b": 1, "c": 1}},
    )
    assert direct.status_code == 409 and direct.json()["error"]["code"] == "version_locked"
    body = {"expected_revision": 1, "version": {"a": 0, "b": 1, "c": 1}, "reason": "Entrega revisada"}
    endpoint = "/api/v1/projects/" + project["id"] + "/version"
    preview = client.post(endpoint + "/preview", json=body)
    assert preview.status_code == 200
    assert client.get("/api/v1/projects/" + project["id"]).json()["version"] is None
    assert (
        client.post(endpoint, json=body, headers={"Idempotency-Key": "missing-confirmation"}).status_code
        == 409
    )
    token = preview.json()["confirmation_token"]
    changed = {**body, "version": {"a": 0, "b": 1, "c": 2}}
    assert (
        client.post(
            endpoint, json=changed, headers={"Idempotency-Key": "changed-plan", "X-Confirmation-Token": token}
        ).status_code
        == 409
    )
    applied = client.post(
        endpoint, json=body, headers={"Idempotency-Key": "release-test", "X-Confirmation-Token": token}
    )
    assert applied.status_code == 200 and applied.json()["version"] == body["version"]
    assert (
        client.post(
            endpoint, json=body, headers={"Idempotency-Key": "release-test", "X-Confirmation-Token": token}
        ).json()["revision"]
        == 2
    )
    assert len(client.get("/api/v1/projects/" + project["id"] + "/versions").json()) == 1


def test_part_versions_require_the_same_confirmation(client, project_root):
    project = client.post("/api/v1/projects", json={"name": "Parts", "root_path": str(project_root)}).json()
    part = client.post(
        "/api/v1/projects/" + project["id"] + "/parts", json={"name": "Firmware", "relative_path": "firmware"}
    ).json()
    body = {"expected_revision": 1, "version": {"a": 1, "b": 0, "c": 255}, "reason": "Firmware revisado"}
    endpoint = "/api/v1/parts/" + part["id"] + "/version"
    assert (
        client.patch(
            "/api/v1/parts/" + part["id"], json={"expected_revision": 1, "version": body["version"]}
        ).status_code
        == 409
    )
    preview = client.post(endpoint + "/preview", json=body).json()
    response = client.post(
        endpoint,
        json=body,
        headers={"Idempotency-Key": "part-release", "X-Confirmation-Token": preview["confirmation_token"]},
    )
    assert response.status_code == 200 and response.json()["version"] == body["version"]


def test_activity_can_read_recent_events_without_changing_cursor_order(client):
    for index in range(4):
        assert client.put("/api/v1/settings/preferences", json={"example": index}).status_code == 200
    all_events = client.get("/api/v1/events").json()
    recent = client.get("/api/v1/events?latest=true&limit=2").json()
    assert recent == all_events[-2:]
    assert client.get("/api/v1/events?limit=2").json() == all_events[:2]
    assert client.get(f"/api/v1/events?after={recent[0]['sequence']}").json() == recent[1:]
