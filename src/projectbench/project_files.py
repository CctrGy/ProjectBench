"""Project-owned portable metadata and a local, non-replayable stock snapshot.

The queue lives in settings and commits with the business operation. Files are
written afterwards: an unavailable disk must never turn a committed stock move
into a failed request that the caller might repeat.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import uuid
from pathlib import Path

from pydantic import ValidationError

from .classification import record_classification
from .database import encode, now
from .errors import DomainError, require
from .file_io import replace_file
from .folder_icons import apply_folder_icons, linked
from .models import ProjectManifest

PREFIX = "project_files."


def safe_automation(value):
    clean = json.loads(encode(value))

    def visit(item):
        if isinstance(item, dict):
            for key, child in list(item.items()):
                if key == "environment" and isinstance(child, dict):
                    item[key] = {
                        name: content
                        for name, content in child.items()
                        if not re.search(r"secret|token|password|api.?key", name, re.IGNORECASE)
                    }
                else:
                    visit(child)
        elif isinstance(item, list):
            for child in item:
                visit(child)

    visit(clean)
    return clean


def file_target(root, filename="projectbench.json"):
    root = Path(root).resolve()
    path = root / ".project" / filename
    require(root.is_dir(), "metadata_root", "La carpeta del proyecto no está disponible.", 409)
    require(
        path.resolve().is_relative_to(root) and not path.is_symlink() and not linked(root / ".project"),
        "outside_project",
        "Los metadatos deben permanecer dentro del proyecto.",
        403,
    )
    return path


def atomic_json(path, value):
    content = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if path.is_file() and path.read_bytes() == content:
        return hashlib.sha256(content).hexdigest()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(".projectbench-" + uuid.uuid4().hex + ".tmp")
    try:
        with temporary.open("xb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        replace_file(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return hashlib.sha256(content).hexdigest()


class ProjectFiles:
    def __init__(self, store):
        self.store = store

    @staticmethod
    def status(connection, project_id):
        row = connection.execute("SELECT value FROM settings WHERE key=?", (PREFIX + project_id,)).fetchone()
        return json.loads(row[0]) if row else {"status": "unmanaged", "pending": False}

    @staticmethod
    def save_status(connection, project_id, state):
        connection.execute(
            "INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (PREFIX + project_id, encode(state)),
        )

    @classmethod
    def enqueue(cls, connection, project_id):
        state = cls.status(connection, project_id)
        state.update(pending=True, changed_at=now())
        cls.save_status(connection, project_id, state)

    @classmethod
    def changed(cls, connection, action, entity, key, payload):
        if action.startswith("project.metadata."):
            return
        projects = set()
        if entity in {"project", "projects"}:
            if action in {"project.created", "projects.updated", "version.changed", "parts.related"}:
                projects.add(key)
        elif entity in {"part", "parts", "need"}:
            if payload.get("project_id"):
                projects.add(payload["project_id"])
            else:
                table = "material_needs" if entity == "need" else "parts"
                row = connection.execute(f"SELECT project_id FROM {table} WHERE id=?", (key,)).fetchone()
                if row:
                    projects.add(row[0])
        elif entity == "movement":
            locations = [
                endpoint["location_id"]
                for endpoint in (payload.get("source"), payload.get("destination"))
                if endpoint
            ]
            for location in locations:
                row = connection.execute(
                    "SELECT project_id FROM locations WHERE id=?", (location,)
                ).fetchone()
                if row and row[0]:
                    projects.add(row[0])
        elif entity in {"variant", "variants"}:
            projects.update(
                row[0]
                for row in connection.execute(
                    "SELECT project_id FROM material_needs WHERE variant_id=? UNION SELECT l.project_id FROM balances b JOIN locations l ON l.id=b.location_id WHERE b.variant_id=? AND l.project_id IS NOT NULL",
                    (key, key),
                )
            )
        elif entity == "condition":
            projects.update(
                row[0]
                for row in connection.execute(
                    "SELECT DISTINCT l.project_id FROM balances b JOIN locations l ON l.id=b.location_id WHERE b.condition_id=? AND l.project_id IS NOT NULL",
                    (key,),
                )
            )
        elif entity == "location":
            row = connection.execute("SELECT project_id FROM locations WHERE id=?", (key,)).fetchone()
            if row and row[0]:
                projects.add(row[0])
        for project_id in projects:
            cls.enqueue(connection, project_id)

    def assembly(self, connection, project):
        paths = {part["id"]: part["relative_path"] for part in project["parts"]}
        requirements = []
        for row in connection.execute(
            "SELECT * FROM material_needs WHERE project_id=? ORDER BY created_at,id", (project["id"],)
        ):
            variant = self.store.get(connection, "variants", row["variant_id"])
            component = {
                key: variant[key]
                for key in (
                    "name",
                    "family",
                    "part_number",
                    "manufacturer",
                    "category",
                    "subcategory",
                    "package",
                    "description",
                    "tags",
                    "references",
                    "specs",
                    "lcsc_code",
                )
            }
            requirements.append(
                {
                    "component_id": variant["id"],
                    "component": component,
                    "part_path": paths.get(row["part_id"]),
                    "quantity": row["quantity"],
                    "notes": row["notes"],
                }
            )
        return requirements

    def manifest(self, connection, project, existing):
        old_parts = {
            part.get("relative_path"): part for part in existing.get("parts", []) if isinstance(part, dict)
        }
        identities = {
            part["id"]: part["metadata"].get("portable_id", part["id"]) for part in project["parts"]
        }
        parts = [
            {
                **old_parts.get(part["relative_path"], {}),
                **{key: part[key] for key in ("name", "kind", "relative_path", "description", "version")},
                "id": identities[part["id"]],
                "parent_id": identities.get(part["parent_id"]),
                "classification": record_classification(part),
            }
            for part in project["parts"]
        ]
        value = {
            **existing,
            "format": "projectbench.project",
            "schema": 1,
            "id": existing.get("id") or project["metadata"].get("portable_id", project["id"]),
            **{key: project[key] for key in ("name", "kind", "status", "description", "version")},
            "parts": parts,
            "content_types": project.get("content_types", []),
            "classification": record_classification(project),
            "automation": safe_automation(
                project["metadata"].get("automation", {"recipes": [], "profiles": {}})
            ),
            "assembly": self.assembly(connection, project),
            "workspace": safe_automation(project["metadata"].get("workspace")),
        }
        return ProjectManifest.model_validate(value).model_dump(by_alias=True, mode="json")

    @classmethod
    def adopt(cls, connection, project_id, target):
        state = cls.status(connection, project_id)
        state.update(
            managed=True,
            digest=hashlib.sha256(target.read_bytes()).hexdigest(),
            root=str(target.parent.parent),
            pending=True,
            status="pending",
            error=None,
        )
        cls.save_status(connection, project_id, state)

    def sync(self, connection, project_id, state):
        project = self.store._project(connection, project_id)
        target = file_target(project["root_path"])
        existing = {}
        if target.exists():
            require(
                target.is_file() and target.stat().st_size <= 2 * 1024 * 1024,
                "metadata_file",
                "El manifiesto no es un archivo JSON válido de tamaño admitido.",
                409,
            )
            existing = json.loads(target.read_text(encoding="utf-8-sig"))
            require(
                isinstance(existing, dict) and existing.get("format") == "projectbench.project",
                "metadata_foreign",
                "El archivo existente se conserva. Revísalo en Metadatos antes de vincularlo.",
                409,
            )
            require(
                state.get("managed") and state.get("root") == str(target.parent.parent),
                "metadata_review",
                "Hay metadatos previos. Cárgalos o revísalos en Metadatos para activar la sincronización.",
                409,
            )
            digest = hashlib.sha256(target.read_bytes()).hexdigest()
            require(
                digest == state.get("digest"),
                "metadata_changed",
                "El manifiesto cambió fuera de ProjectBench. Revisa sus datos en Metadatos.",
                409,
            )
        manifest = self.manifest(connection, project, existing)
        if state.get("version_hints"):
            manifest["imported_versions"] = [
                hint for hint in state["version_hints"] if hint.get("version") is not None
            ]
        if not existing and state.get("portable_id"):
            manifest["id"] = state["portable_id"]
        state.update(
            managed=True,
            root=str(target.parent.parent),
            portable_id=manifest["id"],
            digest=atomic_json(target, manifest),
        )
        # A local observation, never replayed as inventory when loading a project.
        materials = self.store._materials(connection, project_id)
        paths = {part["id"]: part["relative_path"] for part in project["parts"]}
        snapshot = {
            "format": "projectbench.hardware-snapshot",
            "schema": 1,
            "project_id": manifest["id"],
            "recorded_at": state.get("changed_at", now()),
            "stock_authority": "sqlite",
            "replay_stock": False,
            "assembly": materials["assembly"],
            "assigned": [
                {
                    "component_id": row["variant_id"],
                    "name": self.store.get(connection, "variants", row["variant_id"])["name"],
                    "part_path": paths.get(row["part_id"]),
                    "location_id": row["location_id"],
                    "location": row["location_name"],
                    "condition_id": row["condition_id"],
                    "condition": row["condition_name"],
                    "usable": row["usable"],
                    "quantity": row["quantity"],
                }
                for row in materials["in_use"]
            ],
        }
        atomic_json(file_target(project["root_path"], "hardware.local.json"), snapshot)
        root = Path(project["root_path"]).resolve()
        version_file = root / ".version"
        require(version_file.resolve().is_relative_to(root) and not version_file.is_symlink(),
                "outside_project", "El registro .version debe permanecer dentro del proyecto.", 403)
        if not version_file.exists():
            atomic_json(version_file, {"format": "projectbench.composition", "schema": 1,
                                      "project_id": manifest["id"], "markers": []})
        workspace = project["metadata"].get("workspace") or {}
        if (root / ".hardware").is_dir() or manifest["assembly"] or workspace.get("pending_materials"):
            path = root / ".hardware/materials.json"
            require(path.resolve().is_relative_to(root) and not path.is_symlink(),
                    "outside_project", "La lista de materiales debe permanecer dentro del proyecto.", 403)
            if path.exists():
                require(path.is_file() and state.get("hardware_digest") == hashlib.sha256(path.read_bytes()).hexdigest(),
                        "hardware_changed", "La lista .hardware/materials.json cambió externamente; se conserva para revisión.", 409)
            state["hardware_digest"] = atomic_json(path, {
                "format": "projectbench.materials", "schema": 1, "project_id": manifest["id"],
                "revision": workspace.get("hardware_revision", ""),
                "assembly": manifest["assembly"], "pending": workspace.get("pending_materials", []),
                "authority": "sqlite", "replay_stock": False,
            })
        state.update(status="synced", pending=False, error=None, synced_at=now())
        state["icons"] = apply_folder_icons(root, workspace.get("sections", []))

    def flush(self):
        # Serialized with business writes so an older export cannot overwrite a
        # newer movement. Failed exports remain durable and can be retried.
        with self.store.db.transaction() as connection:
            rows = connection.execute(
                "SELECT key,value FROM settings WHERE key LIKE ?", (PREFIX + "%",)
            ).fetchall()
            for row in rows:
                state = json.loads(row["value"])
                if not state.get("pending"):
                    continue
                project_id = row["key"][len(PREFIX) :]
                try:
                    self.sync(connection, project_id, state)
                except (OSError, ValueError, DomainError, ValidationError) as exc:
                    state.update(pending=True, status="needs_review", error=str(exc))
                self.save_status(connection, project_id, state)

    def retry(self, project_id):
        with self.store.db.transaction() as connection:
            self.store.get(connection, "projects", project_id)
            self.enqueue(connection, project_id)
        self.flush()
        with self.store.db.transaction(False) as connection:
            return self.status(connection, project_id)


def flush_safely(store):
    try:
        ProjectFiles(store).flush()
    except (OSError, sqlite3.Error, DomainError):
        # The pending flag was committed with the original operation.
        pass
