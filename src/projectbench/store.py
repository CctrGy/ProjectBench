from __future__ import annotations

import hashlib
import json
import re
import uuid
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

from .classification import project_classification, record_classification
from .database import Database, encode, now
from .errors import require
from .models import MovementBatch, MovementCreate, ProjectCreate, VariantCreate
from .project_files import ProjectFiles, flush_safely
from .project_storage import available_directory, documents_directory, project_destination
from .security import Confirmations

JSON_FIELDS = {"metadata", "specs", "tags", "references", "payload"}
TABLES = {
    "projects",
    "parts",
    "variants",
    "locations",
    "conditions",
    "material_needs",
    "movements",
    "documents",
}
MAX_QUANTITY = 9_223_372_036_854_775_807
DANGEROUS = {"consume", "discard", "adjustment"}


def identifier():
    return str(uuid.uuid4())


def row_json(row):
    value = dict(row)
    for key in JSON_FIELDS & value.keys():
        value[key] = json.loads(value[key])
    if "a" in value:
        value["version"] = None if value["a"] is None else {key: value[key] for key in "abc"}
        for key in "abc":
            del value[key]
    for key in ("archived", "usable", "verified", "is_default"):
        if key in value:
            value[key] = bool(value[key])
    if "root_path" in value or "relative_path" in value:
        value["classification"] = record_classification(value)
    return value


def insert(connection, table, values):
    columns = ",".join('"' + key + '"' for key in values)
    placeholders = ",".join("?" for _ in values)
    connection.execute(f"INSERT INTO {table}({columns}) VALUES({placeholders})", tuple(values.values()))


class Store:
    def __init__(self, data_dir):
        self.db = Database(Path(data_dir))
        self.db.initialize()
        self.confirmations = Confirmations(self.db.data_dir)
        self.db.flush_events()
        flush_safely(self)

    @contextmanager
    def write(self):
        with self.db.transaction() as connection:
            yield connection
        self.db.flush_events()
        flush_safely(self)

    @staticmethod
    def get(connection, table, key):
        assert table in TABLES
        row = connection.execute(f"SELECT * FROM {table} WHERE id=?", (key,)).fetchone()
        require(row is not None, "not_found", "No se encontró el registro solicitado.", 404)
        return row_json(row)

    @staticmethod
    def event(connection, action, entity_type, entity_id, payload):
        from .accounts import actor

        if actor.get():
            payload = {**payload, "actor_user_id": actor.get()}
        insert(
            connection,
            "events",
            {
                "id": identifier(),
                "action": action,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "payload": encode(payload),
                "created_at": now(),
            },
        )
        ProjectFiles.changed(connection, action, entity_type, entity_id, payload)

    @staticmethod
    def columns(data):
        data = dict(data)
        if "version" in data:
            version = data.pop("version")
            data.update({key: version[key] if version else None for key in "abc"})
        for key in JSON_FIELDS & data.keys():
            data[key] = encode(data[key])
        for key, value in list(data.items()):
            if isinstance(value, bool):
                data[key] = int(value)
        return data

    @staticmethod
    def history(connection, owner, key, version):
        if version:
            insert(
                connection,
                "version_history",
                {"id": identifier(), owner + "_id": key, **version, "created_at": now()},
            )

    @staticmethod
    def root_path(value):
        path = Path(value).expanduser()
        require(
            path.is_absolute() and path.is_dir(),
            "invalid_root",
            "La carpeta raíz debe ser absoluta y existir.",
        )
        return str(path.resolve())

    @staticmethod
    def part_path(root, value):
        relative = PurePosixPath(value.replace("\\", "/"))
        require(
            not relative.is_absolute() and ".." not in relative.parts and ":" not in value,
            "invalid_part_path",
            "La parte debe estar dentro de la carpeta raíz.",
        )
        path = (Path(root) / str(relative)).resolve()
        require(path.is_relative_to(Path(root).resolve()), "invalid_part_path", "La ruta sale del proyecto.")
        return str(relative)

    def _create_project(self, connection, data):
        values = data.model_dump(mode="json")
        values["root_path"] = self.root_path(values["root_path"])
        key, timestamp = identifier(), now()
        insert(
            connection,
            "projects",
            {"id": key, **self.columns(values), "created_at": timestamp, "updated_at": timestamp},
        )
        insert(
            connection,
            "locations",
            {
                "id": identifier(),
                "name": data.name,
                "kind": "project",
                "project_id": key,
                "is_default": 1,
                "created_at": timestamp,
            },
        )
        self.history(connection, "project", key, values["version"])
        self.event(connection, "project.created", "project", key, {"name": data.name})
        return self._project(connection, key)

    def create_project(self, data: ProjectCreate):
        root = self.get_project_path()["path"] if data.create_folder else None
        created = None
        try:
            with self.write() as connection:
                if data.create_folder:
                    destination = project_destination(root, data.name)
                    require(not data.root_path or Path(data.root_path) == destination,
                            "project_destination_changed", "El destino ha cambiado. Revisa la ruta propuesta.", 409)
                    registered = connection.execute("SELECT root_path FROM projects").fetchall()
                    require(not any(Path(row[0]).resolve() == destination.resolve() for row in registered),
                            "project_folder_collision", "La ruta ya pertenece a un proyecto registrado.", 409)
                    try:
                        destination.mkdir()
                    except FileExistsError:
                        require(False, "project_folder_collision", "El destino ya existe.", 409)
                    except OSError:
                        require(False, "project_path_unavailable", "No se pudo crear la carpeta de proyecto.")
                    created = destination
                    data = data.model_copy(update={"root_path": str(destination)})
                value = self._create_project(connection, data)
        except Exception:
            if created is not None:
                try:
                    created.rmdir()  # Never delete contents, even if another process wrote them.
                except OSError:
                    pass
            raise
        return self.project(value["id"])

    def get_project_path(self):
        value = self.get_setting("project_path")
        if value is None:
            path = documents_directory() / "ProjectBench"
            try:
                path.mkdir(exist_ok=True)
            except OSError:
                require(False, "project_path_unavailable", "No se pudo inicializar Documentos/ProjectBench.")
            value = self.set_project_path({"path": str(path)})
        return value

    def set_project_path(self, value):
        path = available_directory(value.get("path"))
        return self.set_setting("project_path", {"path": str(path)})

    def _project(self, connection, key):
        value = self.get(connection, "projects", key)
        value["location_id"] = connection.execute(
            "SELECT id FROM locations WHERE project_id=? AND part_id IS NULL AND is_default=1", (key,)
        ).fetchone()[0]
        value["parts"] = [
            row_json(r)
            for r in connection.execute(
                "SELECT * FROM parts WHERE project_id=? ORDER BY created_at,id", (key,)
            )
        ]
        value["relations"] = [
            dict(r)
            for r in connection.execute(
                "SELECT r.* FROM part_relations r JOIN parts p ON p.id=r.source_id WHERE p.project_id=?",
                (key,),
            )
        ]
        for part in value["parts"]:
            part["location_id"] = connection.execute(
                "SELECT id FROM locations WHERE part_id=? AND is_default=1", (part["id"],)
            ).fetchone()[0]
        value["content_types"] = self.project_types(value, value["parts"])
        value["classification"] = project_classification(value, value["parts"])
        value["parts_count"] = len(value["parts"])
        value["metadata_sync"] = ProjectFiles.status(connection, key)
        return value

    @staticmethod
    def project_types(project, parts=()):
        declared = project["metadata"].get("content_types", [])
        if not isinstance(declared, list):
            declared = []
        values = [value for value in declared if isinstance(value, str) and value.strip()]
        if not values and project["kind"] != "mixed":
            values.append(project["kind"])
        values.extend(part["kind"] for part in parts)
        return list(dict.fromkeys(values)) or [project["kind"]]

    def project(self, key):
        with self.db.transaction(False) as connection:
            return self._project(connection, key)

    def projects(self, q="", status=None, limit=100, offset=0):
        where, params = ["1=1"], []
        if q:
            where.append("(name LIKE ? OR description LIKE ? OR root_path LIKE ?)")
            params.extend(["%" + q + "%"] * 3)
        if status:
            where.append("status=?")
            params.append(status)
        clause = " AND ".join(where)
        with self.db.transaction(False) as connection:
            total = connection.execute("SELECT count(*) FROM projects WHERE " + clause, params).fetchone()[0]
            rows = connection.execute(
                "SELECT * FROM projects WHERE " + clause + " ORDER BY name,id LIMIT ? OFFSET ?",
                [*params, limit, offset],
            )
            items = [row_json(row) for row in rows]
            for item in items:
                parts = [
                    row_json(row)
                    for row in connection.execute(
                        "SELECT * FROM parts WHERE project_id=? ORDER BY created_at,id", (item["id"],)
                    )
                ]
                item["content_types"] = self.project_types(item, parts)
                item["classification"] = project_classification(item, parts)
                item["parts_count"] = len(parts)
            return {"items": items, "total": total, "limit": limit, "offset": offset}

    def _update(self, connection, table, key, data, allow_version=False):
        assert table in {"projects", "parts", "variants"}
        changes = data.model_dump(mode="json", exclude_unset=True)
        require(
            "version" not in changes or allow_version,
            "version_locked",
            "Gestiona la versión mediante previsualización y confirmación.",
            409,
        )
        revision = changes.pop("expected_revision")
        require(changes, "empty_update", "No hay cambios que guardar.")
        for field, value in changes.items():
            require(
                value is not None or field in {"version", "purchase_date"},
                "null_field",
                f"{field} no admite null.",
            )
        old = self.get(connection, table, key)
        require(
            old["revision"] == revision,
            "revision_conflict",
            "La ficha cambió; vuelve a cargarla antes de guardar.",
            409,
        )
        if table == "projects" and "root_path" in changes:
            changes["root_path"] = self.root_path(changes["root_path"])
            for part in connection.execute("SELECT relative_path FROM parts WHERE project_id=?", (key,)):
                self.part_path(changes["root_path"], part["relative_path"])
        if table == "parts" and "relative_path" in changes:
            project = self.get(connection, "projects", old["project_id"])
            changes["relative_path"] = self.part_path(project["root_path"], changes["relative_path"])
        if table == "variants":
            self._check_duplicate(connection, {**old, **changes}, excluding=key)
        if table == "projects" and ("metadata" in changes or "root_path" in changes):
            workspace = changes.get("metadata", old["metadata"]).get("workspace")
            if workspace is not None:
                from .models import WorkspaceConfig
                from .project_structure import ProjectStructure
                project = {**self._project(connection, key), **changes}
                ProjectStructure(self, None).validate(project, Path(project["root_path"]).resolve(),
                                                     WorkspaceConfig.model_validate(workspace))
        values = self.columns(changes)
        values.update(updated_at=now(), revision=revision + 1)
        columns = ",".join('"' + name + '"=?' for name in values)
        connection.execute(f"UPDATE {table} SET {columns} WHERE id=?", [*values.values(), key])
        if table in {"projects", "parts"} and "version" in changes and changes["version"] != old["version"]:
            self.history(connection, "project" if table == "projects" else "part", key, changes["version"])
        self.event(
            connection,
            table + ".updated",
            table,
            key,
            {"fields": sorted(changes), "revision": revision + 1},
        )
        return self._project(connection, key) if table == "projects" else self.get(connection, table, key)

    def update(self, table, key, data):
        with self.write() as connection:
            return self._update(connection, table, key, data)

    def _version_payload(self, table, key, data):
        require(
            table in {"projects", "parts"},
            "invalid_owner",
            "La versión debe pertenecer a un proyecto o parte.",
        )
        return {"table": table, "id": key, **data.model_dump(mode="json")}

    def _apply_version(self, connection, payload):
        from .models import PartUpdate, ProjectUpdate

        old = self.get(connection, payload["table"], payload["id"])
        require(
            old["version"] != payload["version"],
            "version_unchanged",
            "La versión propuesta ya está asignada.",
            409,
        )
        model = ProjectUpdate if payload["table"] == "projects" else PartUpdate
        change = model(expected_revision=payload["expected_revision"], version=payload["version"])
        result = self._update(connection, payload["table"], payload["id"], change, allow_version=True)
        self.event(
            connection,
            "version.changed",
            payload["table"],
            payload["id"],
            {"before": old["version"], "after": payload["version"], "reason": payload["reason"]},
        )
        return result

    def preview_version(self, table, key, data):
        payload = self._version_payload(table, key, data)
        with self.db.transaction() as connection:
            connection.execute("SAVEPOINT version_preview")
            try:
                self._apply_version(connection, payload)
            finally:
                connection.execute("ROLLBACK TO version_preview")
                connection.execute("RELEASE version_preview")
        return {
            "plan": payload,
            "confirmation_token": self.confirmations.issue("version", payload),
            "expires_in": 300,
        }

    def change_version(self, table, key, data, operation_key, confirmation):
        payload = self._version_payload(table, key, data)
        return self._operation(
            operation_key,
            "version",
            payload,
            lambda connection: self._apply_version(connection, payload),
            confirmation,
            True,
        )

    def create_part(self, project_id, data):
        with self.write() as connection:
            return self._create_part(connection, project_id, data)

    def _create_part(self, connection, project_id, data):
        project = self.get(connection, "projects", project_id)
        values = data.model_dump(mode="json")
        values["relative_path"] = self.part_path(project["root_path"], values["relative_path"])
        if data.parent_id:
            parent = self.get(connection, "parts", data.parent_id)
            require(
                parent["project_id"] == project_id,
                "part_scope",
                "La parte padre pertenece a otro proyecto.",
            )
        key, timestamp = identifier(), now()
        insert(
            connection,
            "parts",
            {
                "id": key,
                "project_id": project_id,
                **self.columns(values),
                "created_at": timestamp,
                "updated_at": timestamp,
            },
        )
        insert(
            connection,
            "locations",
            {
                "id": identifier(),
                "name": data.name,
                "kind": "project",
                "project_id": project_id,
                "part_id": key,
                "is_default": 1,
                "created_at": timestamp,
            },
        )
        self.history(connection, "part", key, values["version"])
        self.event(connection, "part.created", "part", key, {"project_id": project_id})
        result = self.get(connection, "parts", key)
        result["location_id"] = connection.execute(
            "SELECT id FROM locations WHERE part_id=? AND is_default=1", (key,)
        ).fetchone()[0]
        return result

    def relate_parts(self, data):
        with self.write() as connection:
            source = self.get(connection, "parts", data.source_id)
            target = self.get(connection, "parts", data.target_id)
            require(
                source["project_id"] == target["project_id"],
                "part_scope",
                "Ambas partes deben pertenecer al mismo proyecto.",
            )
            insert(connection, "part_relations", data.model_dump())
            self.event(connection, "parts.related", "project", source["project_id"], data.model_dump())
            return data.model_dump()

    def version_history(self, project_id=None, part_id=None):
        owner, key = ("project_id", project_id) if project_id else ("part_id", part_id)
        with self.db.transaction(False) as connection:
            self.get(connection, "projects" if project_id else "parts", key)
            return [
                row_json(r)
                for r in connection.execute(
                    f"SELECT * FROM version_history WHERE {owner}=? ORDER BY created_at,id", (key,)
                )
            ]

    def _check_duplicate(self, connection, values, excluding=""):
        identity = "part_number" if values["part_number"] else "name"
        rows = connection.execute(
            f"SELECT * FROM variants WHERE lower({identity})=lower(?) AND id!=?",
            (values[identity], excluding),
        )
        for row in rows:
            other = row_json(row)
            same = other["manufacturer"].casefold() == values["manufacturer"].casefold()
            same = same and other["package"].casefold() == values["package"].casefold()
            same = same and encode(other["specs"]) == encode(values["specs"])
            require(
                not same,
                "duplicate_variant",
                "Ya existe una variante con esta identidad y especificaciones: " + other["id"],
                409,
            )

    def _create_variant(self, connection, data):
        values = data.model_dump(mode="json")
        self._check_duplicate(connection, values)
        key, timestamp = identifier(), now()
        insert(
            connection,
            "variants",
            {"id": key, **self.columns(values), "created_at": timestamp, "updated_at": timestamp},
        )
        self.event(connection, "variant.created", "variant", key, {"name": data.name})
        return self.get(connection, "variants", key)

    def create_variant(self, data: VariantCreate):
        with self.write() as connection:
            return self._create_variant(connection, data)

    def variants(
        self,
        q="",
        category=None,
        tag=None,
        spec_key=None,
        spec_value=None,
        archived=False,
        limit=100,
        offset=0,
    ):
        where, params = ["archived=?"], [int(archived)]
        if q:
            where.append(
                '(name LIKE ? OR part_number LIKE ? OR manufacturer LIKE ? OR description LIKE ? OR "references" LIKE ?)'
            )
            params.extend(["%" + q + "%"] * 5)
        if category:
            where.append("category=?")
            params.append(category)
        if tag:
            where.append("EXISTS(SELECT 1 FROM json_each(variants.tags) WHERE value=?)")
            params.append(tag)
        if spec_key:
            require(
                re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*", spec_key),
                "invalid_filter",
                "La clave de especificación no es válida.",
            )
            where.append("json_extract(specs,?) IS ?")
            try:
                value = json.loads(spec_value) if spec_value is not None else None
            except ValueError:
                value = spec_value
            require(
                not isinstance(value, (dict, list)), "invalid_filter", "El filtro requiere un valor simple."
            )
            params.extend(["$." + spec_key, value])
        clause = " AND ".join(where)
        with self.db.transaction(False) as connection:
            total = connection.execute("SELECT count(*) FROM variants WHERE " + clause, params).fetchone()[0]
            rows = connection.execute(
                "SELECT * FROM variants WHERE " + clause + " ORDER BY name,id LIMIT ? OFFSET ?",
                [*params, limit, offset],
            )
            return {"items": [row_json(r) for r in rows], "total": total, "limit": limit, "offset": offset}

    def variant(self, key):
        with self.db.transaction(False) as connection:
            result = self.get(connection, "variants", key)
            result["stock"] = self._balances(connection, variant_id=key)
            result["stock_summary"] = {
                "owned": sum(r["quantity"] for r in result["stock"]),
                "in_projects": sum(r["quantity"] for r in result["stock"] if r["project_id"]),
                "available": sum(
                    r["quantity"] for r in result["stock"] if not r["project_id"] and r["usable"]
                ),
                "unusable": sum(r["quantity"] for r in result["stock"] if not r["usable"]),
            }
            result["stock_summary"]["below_minimum"] = (
                result["stock_summary"]["available"] < result["minimum_stock"]
            )
            return result

    def create_condition(self, data):
        with self.write() as connection:
            key = identifier()
            insert(connection, "conditions", {"id": key, "name": data.name, "usable": int(data.usable)})
            self.event(connection, "condition.created", "condition", key, data.model_dump())
            return self.get(connection, "conditions", key)

    def conditions(self):
        with self.db.transaction(False) as connection:
            return [row_json(r) for r in connection.execute("SELECT * FROM conditions ORDER BY name")]

    def update_condition(self, key, data):
        with self.write() as connection:
            self.get(connection, "conditions", key)
            connection.execute(
                "UPDATE conditions SET name=?,usable=? WHERE id=?", (data.name, int(data.usable), key)
            )
            self.event(connection, "condition.updated", "condition", key, data.model_dump())
            return self.get(connection, "conditions", key)

    def create_location(self, data):
        with self.write() as connection:
            if data.parent_id:
                self.get(connection, "locations", data.parent_id)
            if data.kind == "project":
                require(data.project_id, "project_required", "La ubicación de proyecto necesita project_id.")
                self.get(connection, "projects", data.project_id)
                if data.part_id:
                    part = self.get(connection, "parts", data.part_id)
                    require(
                        part["project_id"] == data.project_id,
                        "part_scope",
                        "La parte no pertenece al proyecto.",
                    )
            else:
                require(
                    not data.project_id and not data.part_id,
                    "location_scope",
                    "Esta ubicación no debe enlazar un proyecto.",
                )
            key = identifier()
            insert(connection, "locations", {"id": key, **data.model_dump(), "created_at": now()})
            self.event(connection, "location.created", "location", key, {"name": data.name})
            return self.get(connection, "locations", key)

    def locations(self, project_id=None):
        with self.db.transaction(False) as connection:
            return [
                row_json(r)
                for r in connection.execute(
                    "SELECT * FROM locations"
                    + (" WHERE project_id=?" if project_id else "")
                    + " ORDER BY name,id",
                    (project_id,) if project_id else (),
                )
            ]

    def update_location(self, key, data):
        with self.write() as connection:
            self.get(connection, "locations", key)
            current, seen = data.parent_id, {key}
            while current:
                require(
                    current not in seen,
                    "location_cycle",
                    "La jerarquía de ubicaciones no puede contener ciclos.",
                )
                seen.add(current)
                current = self.get(connection, "locations", current)["parent_id"]
            connection.execute(
                "UPDATE locations SET name=?,parent_id=? WHERE id=?", (data.name, data.parent_id, key)
            )
            self.event(connection, "location.updated", "location", key, data.model_dump())
            return self.get(connection, "locations", key)

    @staticmethod
    def check_integrity(connection):
        sqlite_ok = connection.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        foreign_keys = [tuple(r) for r in connection.execute("PRAGMA foreign_key_check")]
        ledger = {}
        for row in connection.execute(
            "SELECT variant_id,quantity,source_location_id,source_condition_id,destination_location_id,destination_condition_id FROM movements"
        ):
            variant, quantity, source, source_state, target, target_state = tuple(row)
            for location, state, delta in [
                (source, source_state, -quantity),
                (target, target_state, quantity),
            ]:
                if location:
                    key = (variant, location, state)
                    ledger[key] = ledger.get(key, 0) + delta
        balances = {
            tuple(r)[:3]: r[3]
            for r in connection.execute("SELECT variant_id,location_id,condition_id,quantity FROM balances")
        }
        differences = [
            {
                "variant_id": key[0],
                "location_id": key[1],
                "condition_id": key[2],
                "ledger": ledger.get(key, 0),
                "balance": balances.get(key, 0),
            }
            for key in ledger.keys() | balances.keys()
            if ledger.get(key, 0) != balances.get(key, 0)
        ]
        return {
            "ok": sqlite_ok and not foreign_keys and not differences,
            "sqlite_ok": sqlite_ok,
            "foreign_keys": foreign_keys,
            "stock_differences": differences,
        }

    def integrity(self):
        with self.db.transaction(False) as connection:
            return self.check_integrity(connection)

    def summary(self):
        with self.db.transaction(False) as connection:
            balances = self._balances(connection)
            return {
                "projects": connection.execute("SELECT count(*) FROM projects").fetchone()[0],
                "variants": connection.execute("SELECT count(*) FROM variants WHERE archived=0").fetchone()[
                    0
                ],
                "movements": connection.execute("SELECT count(*) FROM movements").fetchone()[0],
                "units_owned": sum(r["quantity"] for r in balances),
                "units_in_projects": sum(r["quantity"] for r in balances if r["project_id"]),
                "units_available": sum(
                    r["quantity"] for r in balances if not r["project_id"] and r["usable"]
                ),
            }

    def _balances(self, connection, variant_id=None, project_id=None, location_id=None):
        where, params = ["b.quantity>0"], []
        for field, value in [
            ("b.variant_id", variant_id),
            ("l.project_id", project_id),
            ("b.location_id", location_id),
        ]:
            if value:
                where.append(field + "=?")
                params.append(value)
        return [
            row_json(r)
            for r in connection.execute(
                """SELECT b.*,l.name AS location_name,l.kind AS location_kind,
            l.project_id,l.part_id,c.name AS condition_name,c.usable FROM balances b
            JOIN locations l ON l.id=b.location_id JOIN conditions c ON c.id=b.condition_id
            WHERE """
                + " AND ".join(where)
                + " ORDER BY b.variant_id,l.name,c.name",
                params,
            )
        ]

    def balances(self, **filters):
        with self.db.transaction(False) as connection:
            return self._balances(connection, **filters)

    def verify_balance(self, data):
        with self.write() as connection:
            result = connection.execute(
                "UPDATE balances SET verified=?,verified_at=? WHERE variant_id=? AND location_id=? AND condition_id=?",
                (
                    int(data.verified),
                    now() if data.verified else None,
                    data.variant_id,
                    data.location_id,
                    data.condition_id,
                ),
            )
            require(result.rowcount == 1, "not_found", "No existe ese grupo de existencias.", 404)
            self.event(connection, "balance.verified", "variant", data.variant_id, data.model_dump())
            return {"verified": data.verified}

    def _apply_movement(self, connection, data, reversed_of=None):
        self.get(connection, "variants", data["variant_id"])
        source, destination = data.get("source"), data.get("destination")
        kind, quantity = data["kind"], data["quantity"]
        require(source or destination, "invalid_movement", "Debe existir origen o destino.")
        require(source != destination, "same_endpoint", "Origen y destino deben ser distintos.")
        if kind == "entry":
            require(not source and destination, "invalid_movement", "Una entrada solo debe tener destino.")
        elif kind in {"consume", "discard"}:
            require(
                source and not destination, "invalid_movement", "Una baja o consumo solo debe tener origen."
            )
        elif kind in {"transfer", "condition"}:
            require(source and destination, "invalid_movement", "Un traslado requiere origen y destino.")
        elif kind == "adjustment":
            require(
                bool(source) != bool(destination), "invalid_movement", "Un ajuste modifica un único extremo."
            )
        if kind == "condition":
            require(
                source["location_id"] == destination["location_id"],
                "invalid_movement",
                "Un cambio de estado conserva ubicación.",
            )
        for endpoint in [source, destination]:
            if endpoint:
                self.get(connection, "locations", endpoint["location_id"])
                self.get(connection, "conditions", endpoint["condition_id"])
        if source:
            cursor = connection.execute(
                """UPDATE balances SET quantity=quantity-?,verified=0,verified_at=NULL
                WHERE variant_id=? AND location_id=? AND condition_id=? AND quantity>=?""",
                (quantity, data["variant_id"], source["location_id"], source["condition_id"], quantity),
            )
            require(
                cursor.rowcount == 1,
                "insufficient_stock",
                "No hay suficientes unidades en el origen y estado elegidos.",
                409,
            )
        if destination:
            key = (data["variant_id"], destination["location_id"], destination["condition_id"])
            previous = connection.execute(
                "SELECT quantity FROM balances WHERE variant_id=? AND location_id=? AND condition_id=?", key
            ).fetchone()
            require(
                (previous[0] if previous else 0) + quantity <= MAX_QUANTITY,
                "quantity_overflow",
                "La cantidad total supera el rango admitido.",
            )
            connection.execute(
                """INSERT INTO balances(variant_id,location_id,condition_id,quantity) VALUES(?,?,?,?)
                ON CONFLICT(variant_id,location_id,condition_id) DO UPDATE SET quantity=quantity+excluded.quantity,verified=0,verified_at=NULL""",
                (*key, quantity),
            )
        key = identifier()
        insert(
            connection,
            "movements",
            {
                "id": key,
                "variant_id": data["variant_id"],
                "quantity": quantity,
                "kind": kind,
                "source_location_id": source["location_id"] if source else None,
                "source_condition_id": source["condition_id"] if source else None,
                "destination_location_id": destination["location_id"] if destination else None,
                "destination_condition_id": destination["condition_id"] if destination else None,
                "reason": data["reason"],
                "metadata": encode(data.get("metadata", {})),
                "created_at": now(),
                "reversed_of": reversed_of,
            },
        )
        self.event(connection, "stock." + kind, "movement", key, data)
        return self.get(connection, "movements", key)

    def preview(self, action, payload):
        with self.db.transaction() as connection:
            connection.execute("SAVEPOINT preview")
            try:
                if action == "movement":
                    results = [self._apply_movement(connection, payload)]
                elif action == "batch":
                    results = [self._apply_movement(connection, item) for item in payload["movements"]]
                elif action == "reverse":
                    inverse = self._inverse(connection, payload["id"], payload["reason"])
                    results = [self._apply_movement(connection, inverse, payload["id"])]
                else:
                    raise ValueError(action)
            finally:
                connection.execute("ROLLBACK TO preview")
                connection.execute("RELEASE preview")
        return {
            "plan": payload,
            "movements": len(results),
            "confirmation_token": self.confirmations.issue(action, payload),
            "expires_in": 300,
        }

    def _operation(self, key, action, payload, callback, confirmation=None, dangerous=False):
        require(
            isinstance(key, str) and 1 <= len(key) <= 128,
            "idempotency_required",
            "Se requiere una clave de idempotencia de 1 a 128 caracteres.",
        )
        digest = hashlib.sha256(encode({"action": action, "payload": payload}).encode()).hexdigest()
        with self.write() as connection:
            previous = connection.execute("SELECT * FROM idempotency WHERE key=?", (key,)).fetchone()
            if previous:
                require(
                    previous["payload_hash"] == digest,
                    "idempotency_conflict",
                    "Esta clave ya se utilizó para otra operación.",
                    409,
                )
                return json.loads(previous["response"])
            if dangerous:
                self.confirmations.verify(confirmation, action, payload)
            result = callback(connection)
            insert(
                connection,
                "idempotency",
                {"key": key, "payload_hash": digest, "response": encode(result), "created_at": now()},
            )
            return result

    def move(self, data: MovementCreate, key, confirmation=None):
        payload = data.model_dump(mode="json")
        return self._operation(
            key,
            "movement",
            payload,
            lambda c: self._apply_movement(c, payload),
            confirmation,
            data.kind in DANGEROUS,
        )

    def batch(self, data: MovementBatch, key, confirmation=None):
        payload = data.model_dump(mode="json")
        return self._operation(
            key,
            "batch",
            payload,
            lambda c: {"items": [self._apply_movement(c, m) for m in payload["movements"]]},
            confirmation,
            any(m.kind in DANGEROUS for m in data.movements),
        )

    def _inverse(self, connection, key, reason):
        original = self.get(connection, "movements", key)
        require(
            not connection.execute("SELECT 1 FROM movements WHERE reversed_of=?", (key,)).fetchone(),
            "already_reversed",
            "Este movimiento ya tiene una reversión.",
            409,
        )

        def endpoint(prefix):
            return (
                {
                    "location_id": original[prefix + "_location_id"],
                    "condition_id": original[prefix + "_condition_id"],
                }
                if original[prefix + "_location_id"]
                else None
            )

        return {
            "variant_id": original["variant_id"],
            "quantity": original["quantity"],
            "kind": "reversal",
            "source": endpoint("destination"),
            "destination": endpoint("source"),
            "reason": reason,
            "metadata": {},
        }

    def reverse(self, key, reason, operation_key, confirmation):
        payload = {"id": key, "reason": reason}
        return self._operation(
            operation_key,
            "reverse",
            payload,
            lambda c: self._apply_movement(c, self._inverse(c, key, reason), key),
            confirmation,
            True,
        )

    def movements(self, variant_id=None, project_id=None, limit=100, offset=0):
        where, params = ["1=1"], []
        if variant_id:
            where.append("m.variant_id=?")
            params.append(variant_id)
        if project_id:
            where.append("""(m.source_location_id IN (SELECT id FROM locations WHERE project_id=?) OR
                m.destination_location_id IN (SELECT id FROM locations WHERE project_id=?))""")
            params.extend([project_id, project_id])
        clause = " AND ".join(where)
        with self.db.transaction(False) as connection:
            total = connection.execute("SELECT count(*) FROM movements m WHERE " + clause, params).fetchone()[
                0
            ]
            rows = connection.execute(
                "SELECT m.* FROM movements m WHERE "
                + clause
                + " ORDER BY created_at DESC,id LIMIT ? OFFSET ?",
                [*params, limit, offset],
            )
            return {"items": [row_json(r) for r in rows], "total": total, "limit": limit, "offset": offset}

    def add_need(self, project_id, data):
        with self.write() as connection:
            self.get(connection, "projects", project_id)
            self.get(connection, "variants", data.variant_id)
            if data.part_id:
                require(
                    self.get(connection, "parts", data.part_id)["project_id"] == project_id,
                    "part_scope",
                    "La parte no pertenece al proyecto.",
                )
            key, timestamp = identifier(), now()
            insert(
                connection,
                "material_needs",
                {
                    "id": key,
                    "project_id": project_id,
                    **data.model_dump(),
                    "created_at": timestamp,
                    "updated_at": timestamp,
                },
            )
            self.event(
                connection, "need.created", "need", key, {"project_id": project_id, "quantity": data.quantity}
            )
            return self.get(connection, "material_needs", key)

    def update_need(self, key, data):
        with self.write() as connection:
            self.get(connection, "material_needs", key)
            connection.execute(
                "UPDATE material_needs SET quantity=?,notes=?,updated_at=? WHERE id=?",
                (data.quantity, data.notes, now(), key),
            )
            self.event(connection, "need.updated", "need", key, data.model_dump())
            return self.get(connection, "material_needs", key)

    def remove_need(self, key):
        with self.write() as connection:
            value = self.get(connection, "material_needs", key)
            connection.execute("DELETE FROM material_needs WHERE id=?", (key,))
            self.event(connection, "need.removed", "need", key, {"project_id": value["project_id"]})
            return {"removed": key, "stock_changed": False}

    def materials(self, project_id):
        with self.db.transaction(False) as connection:
            return self._materials(connection, project_id)

    def _materials(self, connection, project_id):
        self.get(connection, "projects", project_id)
        needs = []
        remaining = {}
        for row in connection.execute(
            "SELECT * FROM material_needs WHERE project_id=? ORDER BY created_at,id", (project_id,)
        ):
            value = dict(row)
            used = connection.execute(
                """SELECT coalesce(sum(b.quantity),0) FROM balances b JOIN locations l ON l.id=b.location_id
                    JOIN conditions c ON c.id=b.condition_id WHERE l.project_id=? AND l.part_id IS ? AND b.variant_id=? AND c.usable=1""",
                (project_id, value["part_id"], value["variant_id"]),
            ).fetchone()[0]
            value.update(in_use=used, missing=max(0, value["quantity"] - used))
            variant = value["variant_id"]
            if variant not in remaining:
                remaining[variant] = connection.execute(
                    "SELECT coalesce(sum(b.quantity),0) FROM balances b JOIN locations l ON l.id=b.location_id JOIN conditions c ON c.id=b.condition_id WHERE b.variant_id=? AND l.kind='warehouse' AND c.usable=1",
                    (variant,)).fetchone()[0]
            value["available_in_warehouse"] = remaining[variant]
            value["covered_from_warehouse"] = min(value["missing"], remaining[variant])
            remaining[variant] -= value["covered_from_warehouse"]
            value["to_acquire"] = value["missing"] - value["covered_from_warehouse"]
            needs.append(value)
        assigned = self._balances(connection, project_id=project_id)
        units = sum(row["quantity"] for row in assigned)
        usable = sum(row["quantity"] for row in assigned if row["usable"])
        missing = sum(row["missing"] for row in needs)
        state = "unassembled" if not units else "assigned" if not needs else "partial" if missing else "ready"
        return {"project_id": project_id, "needs": needs, "in_use": assigned,
                "assembly": {"state": state, "assigned_units": units, "usable_units": usable,
                             "required_units": sum(row["quantity"] for row in needs),
                             "missing_units": missing, "has_assigned_hardware": units > 0},
                "metadata_sync": ProjectFiles.status(connection, project_id)}

    def events(self, after=0, limit=100, latest=False):
        with self.db.transaction(False) as connection:
            order = "DESC" if latest else "ASC"
            rows = [
                row_json(r)
                for r in connection.execute(
                    f"SELECT * FROM events WHERE sequence>? ORDER BY sequence {order} LIMIT ?", (after, limit)
                )
            ]
            return rows[::-1] if latest else rows

    def get_setting(self, key, default=None):
        with self.db.transaction(False) as connection:
            row = connection.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            return json.loads(row[0]) if row else default

    def set_setting(self, key, value):
        try:
            serialized = encode(value)
        except (ValueError, TypeError):
            require(False, "invalid_json", "La configuración requiere valores JSON finitos.")
        with self.write() as connection:
            connection.execute(
                "INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, serialized),
            )
            self.event(connection, "setting.updated", "setting", key, {"key": key})
            return value

    def import_catalog(self, data, key, confirmation):
        payload = data.model_dump(mode="json")

        def apply(connection):
            return {
                "projects": [self._create_project(connection, p) for p in data.projects],
                "variants": [self._create_variant(connection, v) for v in data.variants],
            }

        return self._operation(key, "import_catalog", payload, apply, confirmation, True)

    def preview_import(self, data):
        with self.db.transaction() as connection:
            connection.execute("SAVEPOINT preview")
            try:
                for project in data.projects:
                    self._create_project(connection, project)
                for variant in data.variants:
                    self._create_variant(connection, variant)
            finally:
                connection.execute("ROLLBACK TO preview")
                connection.execute("RELEASE preview")
        payload = data.model_dump(mode="json")
        return {
            "projects": len(data.projects),
            "variants": len(data.variants),
            "confirmation_token": self.confirmations.issue("import_catalog", payload),
        }
