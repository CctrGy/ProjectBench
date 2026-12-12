import json
import shutil
import uuid

from projectbench import project_files


def read(root, name="projectbench.json"):
    return json.loads((root / ".project" / name).read_text(encoding="utf-8"))


def register(client, root, name="Prototipo"):
    response = client.post("/api/v1/projects", json={"name": name, "root_path": str(root)})
    assert response.status_code == 201, response.text
    return response.json()


def hardware(client, project):
    variant = client.post(
        "/api/v1/variants", json={"name": "ESP32 QA", "part_number": "ESP32-QA", "specs": {"voltage": 3.3}}
    ).json()
    location = client.post("/api/v1/locations", json={"name": "Caja", "kind": "warehouse"}).json()
    need = client.post(
        f"/api/v1/projects/{project['id']}/needs",
        json={"variant_id": variant["id"], "quantity": 3, "notes": "Para ensamblar"},
    )
    assert need.status_code == 201
    move(client, variant, 5, None, location["id"], "entry")
    return variant, location


def move(client, variant, quantity, source, destination, kind="transfer", key=None):
    data = {
        "variant_id": variant["id"],
        "quantity": quantity,
        "kind": kind,
        "reason": "Prueba local",
        "source": {"location_id": source} if source else None,
        "destination": {"location_id": destination} if destination else None,
    }
    response = client.post(
        "/api/v1/movements", json=data, headers={"Idempotency-Key": key or uuid.uuid4().hex}
    )
    assert response.status_code == 201, response.text
    return response


def test_registration_and_assignment_return_keep_assembly_list(client, project_root):
    project = register(client, project_root)
    assert project["metadata_sync"]["status"] == "synced"
    assert read(project_root)["assembly"] == []
    assert read(project_root, "hardware.local.json")["assembly"]["assigned_units"] == 0
    variant, warehouse = hardware(client, project)
    requirement = read(project_root)["assembly"][0]
    assert requirement["quantity"] == 3 and requirement["component"]["specs"]["voltage"] == 3.3
    before = (project_root / ".project/projectbench.json").read_bytes()
    move(client, variant, 2, warehouse["id"], project["location_id"])
    snapshot = read(project_root, "hardware.local.json")
    assert snapshot["assembly"]["state"] == "partial" and snapshot["assembly"]["assigned_units"] == 2
    assert snapshot["replay_stock"] is False
    assert (project_root / ".project/projectbench.json").read_bytes() == before
    move(client, variant, 2, project["location_id"], warehouse["id"])
    assert read(project_root, "hardware.local.json")["assembly"]["state"] == "unassembled"
    assert read(project_root)["assembly"][0]["quantity"] == 3
    materials = client.get(f"/api/v1/projects/{project['id']}/materials").json()
    assert materials["needs"][0]["missing"] == 3 and materials["assembly"]["assigned_units"] == 0
    assert materials["metadata_sync"]["status"] == "synced"


def test_preview_is_read_only_and_transfers_sync_both_projects(client, project_root, tmp_path):
    first = register(client, project_root)
    second_root = tmp_path / "second"
    second_root.mkdir()
    second = register(client, second_root, "Segundo")
    variant, warehouse = hardware(client, first)
    before = (project_root / ".project/hardware.local.json").read_bytes()
    preview = client.post(
        "/api/v1/movements/preview",
        json={
            "variant_id": variant["id"],
            "quantity": 2,
            "kind": "transfer",
            "reason": "Solo revisar",
            "source": {"location_id": warehouse["id"]},
            "destination": {"location_id": first["location_id"]},
        },
    )
    assert preview.status_code == 200, preview.text
    assert (project_root / ".project/hardware.local.json").read_bytes() == before
    move(client, variant, 2, warehouse["id"], first["location_id"])
    move(client, variant, 1, first["location_id"], second["location_id"])
    assert read(project_root, "hardware.local.json")["assembly"]["assigned_units"] == 1
    assert read(second_root, "hardware.local.json")["assembly"]["assigned_units"] == 1


def test_failed_file_sync_does_not_repeat_a_committed_stock_move(client, project_root, monkeypatch):
    project = register(client, project_root)
    variant, warehouse = hardware(client, project)
    original = project_files.atomic_json

    def unavailable(path, value):
        raise OSError("Disco temporalmente no disponible")

    monkeypatch.setattr(project_files, "atomic_json", unavailable)
    move(client, variant, 1, warehouse["id"], project["location_id"], key="one-allocation")
    move(client, variant, 1, warehouse["id"], project["location_id"], key="one-allocation")
    materials = client.get(f"/api/v1/projects/{project['id']}/materials").json()
    assert materials["assembly"]["assigned_units"] == 1
    assert materials["metadata_sync"]["pending"] and materials["metadata_sync"]["error"]
    monkeypatch.setattr(project_files, "atomic_json", original)
    assert client.post(f"/api/v1/projects/{project['id']}/sync-project-files").json()["status"] == "synced"
    assert read(project_root, "hardware.local.json")["assembly"]["assigned_units"] == 1


def test_external_manifest_changes_are_preserved_until_review(client, project_root):
    project = register(client, project_root)
    manifest = read(project_root)
    manifest["external_note"] = "Conservar"
    path = project_root / ".project/projectbench.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    before = path.read_bytes()
    hardware(client, project)
    assert path.read_bytes() == before
    status = client.get(f"/api/v1/projects/{project['id']}").json()["metadata_sync"]
    assert status["pending"] and status["status"] == "needs_review"


def test_snapshot_write_failure_is_retried_on_restart(client, project_root, monkeypatch):
    from projectbench.store import Store

    project = register(client, project_root)
    variant, warehouse = hardware(client, project)
    original = project_files.atomic_json

    def fail_snapshot(path, value):
        if path.name == "hardware.local.json":
            raise OSError("Fallo al escribir el estado local")
        return original(path, value)

    monkeypatch.setattr(project_files, "atomic_json", fail_snapshot)
    move(client, variant, 1, warehouse["id"], project["location_id"])
    assert client.get(f"/api/v1/projects/{project['id']}").json()["metadata_sync"]["pending"]
    monkeypatch.setattr(project_files, "atomic_json", original)
    restarted = Store(client.app.state.store.db.data_dir)
    assert restarted.project(project["id"])["metadata_sync"]["status"] == "synced"
    assert read(project_root, "hardware.local.json")["assembly"]["assigned_units"] == 1


def test_importing_new_components_creates_catalog_entries_with_zero_stock(client, project_root):
    project = register(client, project_root)
    value = read(project_root)
    value["assembly"] = [
        {
            "component_id": "from-another-database",
            "component": {"name": "Sensor nuevo", "part_number": "SENSOR-QA", "specs": {"voltage": 5.0}},
            "quantity": 4,
            "notes": "Lista portable",
        }
    ]
    (project_root / ".project/projectbench.json").write_text(json.dumps(value), encoding="utf-8")
    endpoint = f"/api/v1/projects/{project['id']}/metadata/load"
    body = {"expected_revision": project["revision"]}
    preview = client.post(endpoint + "/preview", json=body)
    assert preview.status_code == 200, preview.text
    response = client.post(
        endpoint,
        json=body,
        headers={
            "Idempotency-Key": "import-new-component",
            "X-Confirmation-Token": preview.json()["confirmation_token"],
        },
    )
    assert response.status_code == 200, response.text
    variants = client.get("/api/v1/variants").json()["items"]
    assert len(variants) == 1 and variants[0]["name"] == "Sensor nuevo"
    materials = client.get(f"/api/v1/projects/{project['id']}/materials").json()
    assert materials["needs"][0]["quantity"] == 4
    assert materials["assembly"]["assigned_units"] == 0
    assert client.get("/api/v1/balances").json() == []


def test_duplicate_assembly_entries_are_rejected_before_import(client, project_root):
    project = register(client, project_root)
    value = read(project_root)
    item = {"component": {"name": "Sensor repetido"}, "quantity": 1}
    value["assembly"] = [item, item]
    (project_root / ".project/projectbench.json").write_text(json.dumps(value), encoding="utf-8")
    preview = client.post(f"/api/v1/projects/{project['id']}/metadata/load/preview",
                          json={"expected_revision": project["revision"]})
    assert preview.status_code == 409 and preview.json()["error"]["code"] == "duplicate_assembly"
    assert client.get("/api/v1/variants").json()["total"] == 0


def test_portable_requirements_import_without_stock_and_restore_part_hierarchy(
    client, project_root, tmp_path
):
    project = register(client, project_root)
    part = client.post(
        f"/api/v1/projects/{project['id']}/parts",
        json={"name": "Electrónica", "kind": "hardware", "relative_path": "electronics"},
    ).json()
    child = client.post(
        f"/api/v1/projects/{project['id']}/parts",
        json={
            "name": "Firmware",
            "kind": "firmware",
            "relative_path": "electronics/firmware",
            "parent_id": part["id"],
        },
    ).json()
    variant, warehouse = hardware(client, project)
    client.post(
        f"/api/v1/projects/{project['id']}/needs",
        json={"variant_id": variant["id"], "part_id": child["id"], "quantity": 1},
    )
    move(client, variant, 2, warehouse["id"], project["location_id"])
    imported_root = tmp_path / "copied"
    imported_root.mkdir()
    shutil.copytree(project_root / ".project", imported_root / ".project")
    portable = read(imported_root)
    # Simulate another installation: the component ID is not a stock authority.
    for requirement in portable["assembly"]:
        requirement["component_id"] = "not-a-local-id"
    (imported_root / ".project/projectbench.json").write_text(json.dumps(portable), encoding="utf-8")
    copied = register(client, imported_root, "Copiado")
    assert copied["metadata_sync"]["status"] == "needs_review"
    endpoint = f"/api/v1/projects/{copied['id']}/metadata/load"
    body = {"expected_revision": copied["revision"]}
    preview = client.post(endpoint + "/preview", json=body)
    assert preview.status_code == 200, preview.text
    loaded = client.post(
        endpoint,
        json=body,
        headers={
            "Idempotency-Key": "import-assembly",
            "X-Confirmation-Token": preview.json()["confirmation_token"],
        },
    )
    assert loaded.status_code == 200 and loaded.json()["stock_changed"] is False, loaded.text
    materials = client.get(f"/api/v1/projects/{copied['id']}/materials").json()
    assert len(materials["needs"]) == 2 and materials["assembly"]["assigned_units"] == 0
    parts = client.get(f"/api/v1/projects/{copied['id']}").json()["parts"]
    parent = next(p for p in parts if p["name"] == "Electrónica")
    assert next(p for p in parts if p["name"] == "Firmware")["parent_id"] == parent["id"]
    assert client.get("/api/v1/variants").json()["total"] == 1
    assert read(imported_root, "hardware.local.json")["assembly"]["assigned_units"] == 0
