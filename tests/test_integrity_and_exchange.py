import sqlite3

import pytest
from pydantic import ValidationError

from projectbench.backup import Backups
from projectbench.errors import DomainError
from projectbench.models import (
    LocationCreate,
    LocationUpdate,
    ProjectCreate,
    VariantCreate,
)


def test_location_cycle_rejected_and_catalog_editable(store):
    parent = store.create_location(LocationCreate(name="Armario"))
    child = store.create_location(LocationCreate(name="Caja", parent_id=parent["id"]))
    with pytest.raises(DomainError) as error:
        store.update_location(parent["id"], LocationUpdate(name="Armario", parent_id=child["id"]))
    assert error.value.code == "location_cycle"


def test_non_finite_metadata_is_rejected():
    with pytest.raises(ValidationError):
        VariantCreate(name="Invalid", metadata={"nested": [float("nan")]})


def test_database_constraints_detect_cross_project_scope(store, project_root, tmp_path):
    from projectbench.models import PartCreate

    first = store.create_project(ProjectCreate(name="Primero", root_path=str(project_root)))
    path = tmp_path / "second"
    path.mkdir()
    second = store.create_project(ProjectCreate(name="Segundo", root_path=str(path)))
    part = store.create_part(first["id"], PartCreate(name="Servidor", relative_path="server"))
    connection = store.db.connect()
    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO locations(id,name,kind,project_id,part_id,created_at) VALUES('bad','bad','project',?,?, 'now')",
                (second["id"], part["id"]),
            )
    finally:
        connection.close()


def test_ledger_tampering_blocks_backup(store):
    variant = store.create_variant(VariantCreate(name="Prueba"))
    location = store.create_location(LocationCreate(name="Caja"))
    assert store.integrity()["ok"]
    connection = store.db.connect()
    try:
        connection.execute(
            "INSERT INTO balances(variant_id,location_id,condition_id,quantity) VALUES(?,?,'new',9)",
            (variant["id"], location["id"]),
        )
    finally:
        connection.close()
    assert not store.integrity()["ok"]
    with pytest.raises(DomainError) as error:
        Backups(store).create()
    assert error.value.code == "backup_integrity"


def test_upload_download_and_backup_api(client, project_root):
    project = client.post("/api/v1/projects", json={"name": "Docs", "root_path": str(project_root)}).json()
    result = client.post(
        "/api/v1/documents/upload",
        params={
            "owner_type": "project",
            "owner_id": project["id"],
            "label": "Ficha",
            "filename": "datasheet.txt",
        },
        content="Documento técnico".encode(),
        headers={"Content-Type": "application/octet-stream"},
    )
    assert result.status_code == 201
    document = result.json()
    assert document["source"] == "upload:datasheet.txt"
    assert client.get("/api/v1/documents/" + document["id"] + "/file").content.decode() == "Documento técnico"
    assert (
        client.post(
            "/api/v1/documents/upload",
            params={
                "owner_type": "project",
                "owner_id": project["id"],
                "label": "x",
                "filename": "../escape",
            },
            content=b"x",
            headers={"Content-Type": "application/octet-stream"},
        ).status_code
        == 400
    )
    backup = client.post("/api/v1/backups")
    assert backup.status_code == 201 and backup.json()["documents"] == 1
    assert client.get("/api/v1/backups/" + backup.json()["id"] + "/file").status_code == 200


def test_csv_preview_import_and_conflicts_are_atomic(client):
    content = 'name,part_number,specs\nMódulo,CSV-001,"{""voltage"":3.3}"\n'
    preview = client.post(
        "/api/v1/imports/variants-csv/preview",
        content=content.encode(),
        headers={"Content-Type": "text/csv; charset=utf-8"},
    )
    assert preview.status_code == 200
    assert client.get("/api/v1/variants").json()["total"] == 0
    plan = preview.json()
    applied = client.post(
        "/api/v1/imports/catalog",
        json=plan["payload"],
        headers={"Idempotency-Key": "csv-test", "X-Confirmation-Token": plan["confirmation_token"]},
    )
    assert applied.status_code == 200
    assert client.get("/api/v1/variants").json()["total"] == 1
    assert client.post("/api/v1/imports/catalog/preview", json=plan["payload"]).status_code == 409
    assert client.get("/api/v1/integrity").json()["ok"]


def test_chunked_request_body_limit(client):
    def chunks():
        yield b'{"padding":"'
        for _ in range(11):
            yield b"x" * (1024 * 1024)
        yield b'"}'

    result = client.put(
        "/api/v1/settings/preferences", content=chunks(), headers={"Content-Type": "application/json"}
    )
    assert result.status_code == 413


@pytest.mark.parametrize("filename", ["C:escape", "NUL", "..\\escape", "x\0.txt"])
def test_upload_rejects_windows_device_and_drive_names(client, filename):
    result = client.post(
        "/api/v1/documents/upload",
        params={"owner_type": "project", "owner_id": "unused", "label": "x", "filename": filename},
        content=b"x",
        headers={"Content-Type": "application/octet-stream"},
    )
    assert result.status_code == 400


def test_log_export_failure_preserves_transaction_and_retries(store, monkeypatch):
    from pathlib import Path

    original = Path.open

    def failing_log(path, *args, **kwargs):
        if path.name == "events.log":
            raise PermissionError("Simulated log failure")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", failing_log)
    variant = store.create_variant(VariantCreate(name="Persistent even when log fails"))
    assert store.variant(variant["id"])["name"]
    with store.db.transaction(False) as connection:
        assert connection.execute("SELECT exported FROM events").fetchone()[0] == 0
    monkeypatch.setattr(Path, "open", original)
    store.db.flush_events()
    with store.db.transaction(False) as connection:
        assert connection.execute("SELECT exported FROM events").fetchone()[0] == 1
