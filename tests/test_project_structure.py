import json
import subprocess
import time

from projectbench.project_identity import file_version


def git(root, *args):
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True)
    return result.stdout.strip()


def repository(root):
    root.mkdir(exist_ok=True)
    git(root, "init")
    git(root, "config", "user.name", "Local test")
    git(root, "config", "user.email", "test@example.invalid")
    (root / "protocol.txt").write_text("implementation-v1")
    git(root, "add", ".")
    git(root, "commit", "-m", "Initial")
    return git(root, "rev-parse", "HEAD")


def setup(client, root):
    repository(root / "pc")
    repository(root / "firmware")
    project = client.post("/api/v1/projects", json={"name": "DeskBridje test", "root_path": str(root)}).json()
    base = "/api/v1/projects/" + project["id"]
    request = {
        "expected_revision": project["revision"],
        "folders": [".docs/api", ".docs/cli", ".docs/protocols", ".hardware"],
    }
    preview = client.post(base + "/structure/prepare/preview", json=request)
    assert preview.status_code == 200, preview.text
    prepared = client.post(
        base + "/structure/prepare",
        json=request,
        headers={"X-Confirmation-Token": preview.json()["confirmation_token"]},
    )
    assert prepared.status_code == 200, prepared.text
    return base, client.get(base + "/structure").json()


def edit(client, base, data):
    response = client.put(
        base + "/structure", json={"expected_revision": data["revision"], "workspace": data["workspace"]}
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_composition_protocol_snapshot_restore_and_retry(client, project_root):
    base, data = setup(client, project_root)
    repositories = data["workspace"]["repositories"]
    assert len(repositories) == 2
    spec = ".docs/protocols/usb/README.md"
    data["workspace"]["contracts"] = [
        {
            "id": "usb",
            "name": "USB",
            "path": spec,
            "version": "1",
            "implementations": {r["id"]: "protocol.txt" for r in repositories},
        }
    ]
    for r in repositories:
        r["version"] = "1.2.3" if r["name"] == "pc" else "2.0.1"
        r["protocols"] = {"usb": ["1"]}
    data = edit(client, base, data)
    saved = client.put(base + "/structure/document", json={"path": spec, "text": "USB contract v1"})
    assert saved.status_code == 200, saved.text
    digest = saved.json()["digest"]
    assert client.put(base + "/structure/document", json={"path": spec, "text": "stale"}).status_code == 409
    request = {
        "expected_revision": data["revision"],
        "label": "1.0.0",
        "reason": "Tested together",
        "validated": True,
    }
    preview = client.post(base + "/stable/preview", json=request)
    assert preview.status_code == 200, preview.text
    assert "content" not in preview.json()["plan"]["files"][spec]
    headers = {"X-Confirmation-Token": preview.json()["confirmation_token"], "Idempotency-Key": "stable-test"}
    result = client.post(base + "/stable", json=request, headers=headers)
    assert result.status_code == 200, result.text
    marker = result.json()
    assert client.post(base + "/stable", json=request, headers=headers).json() == marker
    index = json.loads((project_root / ".version").read_text())
    assert len(index["markers"]) == 1
    assert file_version(".version", json.dumps(index)) is None
    assert (project_root / ".hardware/materials.json").is_file()
    publication = client.get(base + "/publication").json()
    publication["publication"]["composition_id"] = marker["id"]
    publication["publication"]["components"] = [
        {
            "repository_id": r["id"],
            "name": r["name"],
            "version": r["version"],
            "commit": r["commit"],
            "downloads": {"Descargar": "https://example.invalid/releases/" + r["version"]},
        }
        for r in marker["repositories"]
    ]
    public = {k: publication[k] for k in ("publication", "contents", "fingerprint")}
    response = client.put(base + "/publication", json=public)
    assert response.status_code == 200, response.text
    assert len(response.json()["publication"]["components"]) == 2
    wrong = {k: response.json()[k] for k in ("publication", "contents", "fingerprint")}
    wrong["publication"]["components"][0]["version"] = "incompatible"
    assert client.put(base + "/publication", json=wrong).status_code == 400
    changed = client.put(
        base + "/structure/document",
        json={"path": spec, "text": "USB contract v2", "expected_digest": digest},
    )
    assert changed.status_code == 200
    comparison = client.get(base + "/stable/" + marker["id"]).json()
    assert next(f for f in comparison["files"] if f["path"] == spec)["changed"]
    restore = {"expected_revision": data["revision"], "marker_id": marker["id"], "paths": [spec]}
    reviewed = client.post(base + "/stable-restore/preview", json=restore)
    recovered = client.post(
        base + "/stable-restore",
        json=restore,
        headers={"X-Confirmation-Token": reviewed.json()["confirmation_token"]},
    )
    assert recovered.status_code == 200, recovered.text
    assert (project_root / spec).read_text() == "USB contract v1"
    assert (project_root / recovered.json()["recovery"]).is_file()
    (project_root / "pc/protocol.txt").write_text("uncommitted")
    assert client.post(base + "/stable/preview", json=request).status_code == 409
    assert len(json.loads((project_root / ".version").read_text())["markers"]) == 1


def test_stable_rejects_stale_protocol_and_preserves_marker(client, project_root):
    base, data = setup(client, project_root)
    path = ".docs/protocols/usb.txt"
    (project_root / path).write_text("revision one")
    repositories = data["workspace"]["repositories"]
    data["workspace"]["contracts"] = [
        {
            "id": "usb",
            "name": "USB",
            "path": path,
            "version": "1",
            "implementations": {r["id"]: "protocol.txt" for r in repositories},
        }
    ]
    for r in repositories:
        r["version"] = "v1.0-custom"
    data = edit(client, base, data)
    request = {
        "expected_revision": data["revision"],
        "label": "Release A",
        "reason": "Tested",
        "validated": True,
    }
    assert client.post(base + "/stable/preview", json=request).status_code == 409
    for r in data["workspace"]["repositories"]:
        r["protocols"] = {"usb": ["1"]}
    data = edit(client, base, data)
    request["expected_revision"] = data["revision"]
    preview = client.post(base + "/stable/preview", json=request)
    assert preview.status_code == 200
    (project_root / path).write_text("changed during review")
    result = client.post(
        base + "/stable",
        json=request,
        headers={
            "X-Confirmation-Token": preview.json()["confirmation_token"],
            "Idempotency-Key": "stale-contract",
        },
    )
    assert result.status_code == 409
    assert json.loads((project_root / ".version").read_text())["markers"] == []


def test_repository_tools_are_scoped_and_tracking_does_not_make_stable(client, project_root):
    base, data = setup(client, project_root)
    pc = next(r for r in data["workspace"]["repositories"] if r["name"] == "pc")
    assert client.get(base + "/tools").status_code == 409
    query = "?repository_id=" + pc["id"]
    overview = client.get(base + "/tools" + query)
    assert overview.status_code == 200
    assert overview.json()["root"] == str(project_root / "pc")
    assert client.get(base + "/git?repository_id=foreign").status_code == 404
    body = {"action": "git-status"}
    preview = client.post(base + "/runs/preview" + query, json=body)
    assert preview.status_code == 200, preview.text
    result = client.post(
        base + "/runs" + query,
        json=body,
        headers={
            "X-Confirmation-Token": preview.json()["confirmation_token"],
            "Idempotency-Key": "scoped-git",
        },
    )
    assert result.status_code == 200, result.text
    run_id = result.json()["id"]
    for _ in range(50):
        result = client.get(base + "/runs/" + run_id).json()
        if result["status"] not in {"queued", "running"}:
            break
        time.sleep(0.05)
    assert result["status"] == "succeeded", result
    assert result["repository_id"] == pc["id"]
    tracking = client.get(base + "/structure").json()
    assert tracking["markers"] == []
    assert tracking["events"][0]["repository_id"] == pc["id"]


def test_restore_project_metadata_preserves_local_secrets_and_inventory(client, project_root):
    import base64

    base, data = setup(client, project_root)
    for r in data["workspace"]["repositories"]:
        r["version"] = "1"
        r["automation"] = {
            "recipes": [
                {
                    "name": "inspect",
                    "label": "Inspect",
                    "command": ["git", "status"],
                    "environment": {"API_TOKEN": "local-test-secret"},
                }
            ],
            "profiles": {},
        }
    data = edit(client, base, data)
    request = {
        "expected_revision": data["revision"],
        "label": "Baseline",
        "reason": "Validated",
        "validated": True,
    }
    preview = client.post(base + "/stable/preview", json=request)
    assert preview.status_code == 200, preview.text
    response = client.post(
        base + "/stable",
        json=request,
        headers={
            "X-Confirmation-Token": preview.json()["confirmation_token"],
            "Idempotency-Key": "metadata-checkpoint",
        },
    )
    assert response.status_code == 200, response.text
    marker = json.loads((project_root / response.json()["path"]).read_text())
    raw = base64.b64decode(marker["files"][".project/projectbench.json"]["content"])
    assert b"local-test-secret" not in raw
    data["workspace"]["sections"][0]["title"] = "Changed title"
    data = edit(client, base, data)
    restore = {
        "expected_revision": data["revision"],
        "marker_id": marker["id"],
        "paths": [".project/projectbench.json"],
    }
    reviewed = client.post(base + "/stable-restore/preview", json=restore)
    assert reviewed.status_code == 200, reviewed.text
    result = client.post(
        base + "/stable-restore",
        json=restore,
        headers={"X-Confirmation-Token": reviewed.json()["confirmation_token"]},
    )
    assert result.status_code == 200, result.text
    restored = client.get(base + "/structure").json()["workspace"]
    assert restored["sections"][0]["title"] != "Changed title"
    assert (
        restored["repositories"][0]["automation"]["recipes"][0]["environment"]["API_TOKEN"]
        == "local-test-secret"
    )
    assert b"local-test-secret" not in (project_root / result.json()["recovery"]).read_bytes()
    assert client.get("/api/v1/integrity").json()["ok"]


def test_workspace_validation_legacy_version_and_material_link(client, project_root):
    (project_root / ".version").write_text("2.3.4")
    base, data = setup(client, project_root)
    backups = list((project_root / ".project/migrations").glob("version-*.txt"))
    assert len(backups) == 1 and backups[0].read_text() == "2.3.4"
    original = json.loads(json.dumps(data))
    data["workspace"]["sections"][0]["path"] = "../escape"
    assert (
        client.put(
            base + "/structure", json={"expected_revision": data["revision"], "workspace": data["workspace"]}
        ).status_code
        == 400
    )
    data = original
    data["workspace"]["sections"][0]["rules"] = {"command": "do not execute"}
    assert (
        client.put(
            base + "/structure", json={"expected_revision": data["revision"], "workspace": data["workspace"]}
        ).status_code
        == 400
    )
    data["workspace"]["sections"][0]["rules"] = {}
    data["workspace"]["pending_materials"] = [
        {"id": "chip", "name": "Controller", "reference": "test-123", "quantity": 2}
    ]
    data = edit(client, base, data)
    variant = client.post("/api/v1/variants", json={"name": "Controller", "part_number": "test-123"}).json()
    linked = client.post(
        base + "/structure/material-link",
        json={"expected_revision": data["revision"], "material_id": "chip", "variant_id": variant["id"]},
    )
    assert linked.status_code == 200, linked.text
    assert linked.json()["stock_changed"] is False
    materials = client.get(base + "/materials").json()
    assert materials["needs"][0]["to_acquire"] == 2
    assert client.get(base + "/structure").json()["workspace"]["pending_materials"] == []
    assert client.get("/api/v1/integrity").json()["ok"]
    portable = json.loads((project_root / ".project/projectbench.json").read_text(encoding="utf-8"))
    assert len(portable["workspace"]["repositories"]) == 2
    assert "root_path" not in portable
