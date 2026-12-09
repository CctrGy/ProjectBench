import sqlite3
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
from pydantic import ValidationError

from projectbench.backup import Backups, restore
from projectbench.documents import Documents
from projectbench.errors import DomainError
from projectbench.models import (
    CatalogImport,
    DocumentCreate,
    LocationCreate,
    MovementBatch,
    MovementCreate,
    NeedCreate,
    PartCreate,
    ProjectCreate,
    ProjectUpdate,
    VariantCreate,
    Version,
    VersionChange,
)
from projectbench.store import Store


def key():
    return uuid.uuid4().hex


def setup_stock(store, root, amount=5):
    project = store.create_project(ProjectCreate(name="Proyecto de prueba", root_path=str(root)))
    variant = store.create_variant(
        VariantCreate(name="ESP32 de prueba", part_number="TEST-ESP32", specs={"voltage": 3.3, "wifi": True})
    )
    warehouse = store.create_location(LocationCreate(name="Caja de prueba"))
    store.move(
        MovementCreate(
            variant_id=variant["id"],
            quantity=amount,
            kind="entry",
            destination={"location_id": warehouse["id"]},
            reason="Entrada de prueba",
        ),
        key(),
    )
    return project, variant, warehouse


@pytest.mark.parametrize("value", [-1, 256, True, 1.0, 1.5, "1", None])
def test_versions_are_strict_uint8(value):
    with pytest.raises(ValidationError):
        Version(a=value, b=0, c=0)


def test_project_parts_versions_and_sql_constraints(store, project_root):
    project = store.create_project(ProjectCreate(name="ProjectBench test", root_path=str(project_root)))
    assert project["version"] is None
    part = store.create_part(
        project["id"],
        PartCreate(name="Servidor", relative_path="server", version={"a": 255, "b": 0, "c": 255}),
    )
    assert part["version"] == {"a": 255, "b": 0, "c": 255}
    change = VersionChange(expected_revision=1, version=Version(a=1, b=2, c=255), reason="Versión validada")
    token = store.preview_version("projects", project["id"], change)["confirmation_token"]
    updated = store.change_version("projects", project["id"], change, key(), token)
    assert updated["version"] == {"a": 1, "b": 2, "c": 255}
    assert store.version_history(project_id=project["id"])[0]["version"] == updated["version"]
    with pytest.raises(DomainError, match="cambió"):
        store.update("projects", project["id"], ProjectUpdate(expected_revision=1, name="Stale"))
    with pytest.raises(DomainError):
        store.create_part(project["id"], PartCreate(name="Escape", relative_path="../outside"))
    connection = store.db.connect()
    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("UPDATE projects SET a=256 WHERE id=?", (project["id"],))
    finally:
        connection.close()


def test_needs_usage_damage_and_return_keep_required_materials(store, project_root):
    project, variant, warehouse = setup_stock(store, project_root)
    need = store.add_need(project["id"], NeedCreate(variant_id=variant["id"], quantity=2))
    assert store.materials(project["id"])["needs"][0]["missing"] == 2
    assignment = MovementCreate(
        variant_id=variant["id"],
        quantity=2,
        kind="transfer",
        source={"location_id": warehouse["id"]},
        destination={"location_id": project["location_id"]},
        reason="Montaje",
    )
    operation_key = key()
    first = store.move(assignment, operation_key)
    assert store.move(assignment, operation_key)["id"] == first["id"]
    assert store.materials(project["id"])["needs"][0]["missing"] == 0
    store.move(
        MovementCreate(
            variant_id=variant["id"],
            quantity=1,
            kind="condition",
            source={"location_id": project["location_id"]},
            destination={"location_id": project["location_id"], "condition_id": "broken"},
            reason="Avería",
        ),
        key(),
    )
    assert store.materials(project["id"])["needs"][0]["missing"] == 1
    batch = MovementBatch(
        movements=[
            MovementCreate(
                variant_id=variant["id"],
                quantity=1,
                kind="transfer",
                source={"location_id": project["location_id"], "condition_id": condition},
                destination={"location_id": warehouse["id"], "condition_id": condition},
                reason="Desmontaje",
            )
            for condition in ["new", "broken"]
        ]
    )
    store.batch(batch, key())
    materials = store.materials(project["id"])
    assert materials["needs"][0]["id"] == need["id"] and materials["needs"][0]["missing"] == 2
    assert materials["in_use"] == []
    assert sum(b["quantity"] for b in store.balances()) == 5
    assert sum(b["quantity"] for b in store.balances() if b["condition_id"] == "broken") == 1


def test_batch_rollback_and_idempotency_conflict(store, project_root):
    project, variant, warehouse = setup_stock(store, project_root)
    items = [
        MovementCreate(
            variant_id=variant["id"],
            quantity=n,
            kind="transfer",
            source={"location_id": warehouse["id"]},
            destination={"location_id": project["location_id"]},
            reason="Lote",
        )
        for n in [2, 4]
    ]
    count = store.movements()["total"]
    with pytest.raises(DomainError):
        store.batch(MovementBatch(movements=items), key())
    assert store.movements()["total"] == count
    assert store.balances(project_id=project["id"]) == []
    operation_key = key()
    store.move(items[0], operation_key)
    with pytest.raises(DomainError) as error:
        store.move(items[1], operation_key)
    assert error.value.code == "idempotency_conflict"


def test_confirmation_is_bound_to_plan_and_preview_is_read_only(store, project_root):
    _project, variant, warehouse = setup_stock(store, project_root)
    discard = MovementCreate(
        variant_id=variant["id"],
        quantity=1,
        kind="discard",
        source={"location_id": warehouse["id"]},
        reason="Baja",
    )
    before = len(store.events())
    with pytest.raises(DomainError) as error:
        store.move(discard, key())
    assert error.value.code == "confirmation_required"
    preview = store.preview("movement", discard.model_dump(mode="json"))
    assert len(store.events()) == before and sum(b["quantity"] for b in store.balances()) == 5
    changed = discard.model_copy(update={"quantity": 2})
    with pytest.raises(DomainError):
        store.move(changed, key(), preview["confirmation_token"])
    result = store.move(discard, key(), preview["confirmation_token"])
    payload = {"id": result["id"], "reason": "Corrección de baja"}
    confirmation = store.preview("reverse", payload)["confirmation_token"]
    store.reverse(result["id"], payload["reason"], key(), confirmation)
    assert sum(b["quantity"] for b in store.balances()) == 5
    with pytest.raises(DomainError):
        store.preview("reverse", payload)


def test_concurrent_transfers_cannot_overspend(store, project_root):
    project, variant, warehouse = setup_stock(store, project_root, amount=1)
    item = MovementCreate(
        variant_id=variant["id"],
        quantity=1,
        kind="transfer",
        source={"location_id": warehouse["id"]},
        destination={"location_id": project["location_id"]},
        reason="Concurrente",
    )

    def transfer(_):
        try:
            store.move(item, key())
            return "ok"
        except DomainError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(transfer, range(2)))
    assert sorted(results) == ["insufficient_stock", "ok"]
    assert sum(b["quantity"] for b in store.balances()) == 1


def test_variants_keep_technical_differences_and_filters(store):
    first = store.create_variant(VariantCreate(name="Módulo", part_number="SAME", specs={"voltage": 3.3}))
    second = store.create_variant(VariantCreate(name="Módulo", part_number="SAME", specs={"voltage": 5.0}))
    assert first["id"] != second["id"]
    with pytest.raises(DomainError) as error:
        store.create_variant(VariantCreate(name="Otro nombre", part_number="SAME", specs={"voltage": 3.3}))
    assert error.value.code == "duplicate_variant"
    assert store.variants(spec_key="voltage", spec_value="3.3")["items"][0]["id"] == first["id"]
    with pytest.raises(DomainError):
        store.variants(spec_key="x') OR 1=1 --", spec_value="1")


def test_part_project_relationships_are_validated(store, project_root, tmp_path):
    first = store.create_project(ProjectCreate(name="Primero", root_path=str(project_root)))
    other_path = tmp_path / "another"
    other_path.mkdir()
    second = store.create_project(ProjectCreate(name="Segundo", root_path=str(other_path)))
    part = store.create_part(first["id"], PartCreate(name="Parte", relative_path="part"))
    variant = store.create_variant(VariantCreate(name="Chip"))
    with pytest.raises(DomainError):
        store.add_need(second["id"], NeedCreate(variant_id=variant["id"], quantity=1, part_id=part["id"]))
    with pytest.raises(DomainError):
        store.create_location(
            LocationCreate(name="Incorrecta", kind="project", project_id=second["id"], part_id=part["id"])
        )


def test_backup_restore_includes_copied_documents_and_preserves_ids(store, project_root, tmp_path):
    project, variant, _warehouse = setup_stock(store, project_root)
    source = tmp_path / "datasheet.txt"
    source.write_text("Ficha técnica de prueba", encoding="utf-8")
    document = Documents(store).create(
        DocumentCreate(
            owner_type="project", owner_id=project["id"], label="Datasheet", mode="copy", source=str(source)
        )
    )
    assert ".docs" in document["stored_path"]
    copy = Backups(store).create()
    restored_path = restore(Backups(store).file(copy["id"]), tmp_path / "restored")
    restored = Store(restored_path.parent)
    assert restored.project(project["id"])["name"] == project["name"]
    assert restored.variant(variant["id"])["stock"][0]["quantity"] == 5
    file, _ = Documents(restored).file(document["id"])
    assert file.read_text(encoding="utf-8") == "Ficha técnica de prueba"
    assert file.is_relative_to(restored_path.parent)
    with pytest.raises(DomainError):
        restore(Backups(store).file(copy["id"]), tmp_path / "restored")


def test_failed_catalog_import_does_not_leave_partial_records(store, project_root):
    data = CatalogImport(
        projects=[
            ProjectCreate(name="Primero", root_path=str(project_root)),
            ProjectCreate(name="Duplicado", root_path=str(project_root)),
        ]
    )
    with pytest.raises(DomainError):
        store.preview_import(data)
    assert store.projects()["total"] == 0


def test_restart_persists_records_and_log_export(store, project_root):
    project, _variant, _warehouse = setup_stock(store, project_root)
    restarted = Store(store.db.data_dir)
    assert restarted.project(project["id"])["root_path"] == str(project_root.resolve())
    assert sum(b["quantity"] for b in restarted.balances()) == 5
    assert (store.db.data_dir / "logs/events.log").is_file()
    with restarted.db.transaction(False) as connection:
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
