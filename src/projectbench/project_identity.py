"""Identidad portable y versiones leidas estaticamente; nunca importa codigo del proyecto."""

from __future__ import annotations

import ast
import configparser
import hashlib
import json
import os
import re
import tomllib
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

from pydantic import ValidationError

from .classification import project_classification, record_classification
from .database import encode, now
from .errors import DomainError, require
from .file_io import replace_file
from .models import (
    NeedCreate,
    PartCreate,
    PartUpdate,
    ProjectManifest,
    ProjectUpdate,
    ToolConfiguration,
    VariantCreate,
    Version,
)
from .project_files import ProjectFiles, safe_automation


def numeric_version(value):
    try:
        if isinstance(value, dict):
            return Version.model_validate(value).model_dump()
        if isinstance(value, (tuple, list)) and len(value) == 3:
            return Version(a=value[0], b=value[1], c=value[2]).model_dump()
        if isinstance(value, str):
            match = re.fullmatch(
                r"[vV]?(\d+)\.(\d+)\.(\d+)(?:[-+][0-9A-Za-z][0-9A-Za-z.+-]*)?", value.strip()
            )
            if match:
                return Version(**dict(zip("abc", map(int, match.groups()), strict=True))).model_dump()
    except (ValidationError, ValueError):
        pass
    return None


def file_version(path, text, specification=None):
    name = Path(path).name.lower()
    try:
        if specification and specification.get("format", "auto") != "auto":
            mode = specification["format"]
            if mode == "text":
                return text.strip()
            if mode in {"json", "toml"}:
                value = json.loads(text) if mode == "json" else tomllib.loads(text)
                for key in specification.get("key", "version").split("."):
                    value = value[key]
                return value
            if mode == "python":
                key = specification.get("key", "version")
                for node in ast.parse(text).body:
                    targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
                    if any(isinstance(target, ast.Name) and target.id == key for target in targets):
                        return ast.literal_eval(node.value)
                return None
        if name in {"version", "version.txt", ".version"}:
            if name == ".version" and text.lstrip().startswith("{"):
                data = json.loads(text)
                if isinstance(data, dict) and data.get("format") == "projectbench.composition":
                    return None
            return text.strip()
        if name in {"package.json", "version.json", "projectbench.json", "project.json"}:
            data = json.loads(text)
            return (
                data.get("version")
                if isinstance(data, dict) and "version" in data
                else data
                if name == "version.json"
                else None
            )
        if name in {"pyproject.toml", "cargo.toml"}:
            data = tomllib.loads(text)
            return (
                data.get("project", {}).get("version")
                or data.get("package", {}).get("version")
                or data.get("tool", {}).get("poetry", {}).get("version")
            )
        if name == "setup.cfg":
            data = configparser.ConfigParser(interpolation=None)
            data.read_string(text)
            return data.get("metadata", "version", fallback=None)
        if name == "pom.xml":
            element = ET.fromstring(text).find("{*}version")
            return element.text if element is not None else None
        if name == "cmakelists.txt":
            match = re.search(r"\bproject\s*\([^)]*\bVERSION\s+([0-9.]+)", text, re.IGNORECASE)
            return match.group(1) if match else None
        if name.endswith((".h", ".hpp")):
            match = re.search(r'#define\s+(?:PROJECT_)?VERSION\s+"([^"\n]+)"', text)
            if match:
                return match.group(1)
            numbers = [
                re.search(r"#define\s+(?:PROJECT_)?VERSION_" + key + r"\s+(\d+)\b", text)
                for key in ("MAJOR", "MINOR", "PATCH")
            ]
            return ".".join(value.group(1) for value in numbers) if all(numbers) else None
        if name.endswith(".py"):
            tree = ast.parse(text)
            for node in tree.body:
                targets = (
                    node.targets
                    if isinstance(node, ast.Assign)
                    else [node.target]
                    if isinstance(node, ast.AnnAssign)
                    else []
                )
                if any(
                    isinstance(target, ast.Name) and target.id in {"__version__", "VERSION"}
                    for target in targets
                ):
                    try:
                        return ast.literal_eval(node.value)
                    except (ValueError, TypeError):
                        continue
    except (ValueError, TypeError, KeyError, AttributeError, SyntaxError, configparser.Error, ET.ParseError):
        return None
    return None


def read_document(path):
    require(
        path.is_file() and path.stat().st_size <= 2 * 1024 * 1024,
        "metadata_file",
        "El archivo de metadatos no existe o es demasiado grande.",
        409,
    )
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
        require(isinstance(value, dict), "metadata_file", "Los metadatos deben ser un objeto JSON.", 409)
        return value
    except (OSError, ValueError) as exc:
        raise DomainError("metadata_file", "No se pudo leer el archivo de metadatos JSON.", 409) from exc


class ProjectIdentity:
    def __init__(self, store, tools):
        self.store, self.tools = store, tools

    @staticmethod
    def target(root):
        path = root / ".project/projectbench.json"
        require(
            path.resolve().is_relative_to(root) and not path.is_symlink(),
            "outside_project",
            "Los metadatos deben permanecer dentro del proyecto.",
            403,
        )
        return path

    def source(self, root):
        target = self.target(root)
        if target.is_file():
            return target, read_document(target)
        legacy = root / ".project/project.json"
        if legacy.is_file() and legacy.resolve().is_relative_to(root):
            value = read_document(legacy)
            return legacy, {
                "format": "projectbench.project",
                "schema": 1,
                "id": value.get("id"),
                "name": value.get("name", root.name),
                "version": numeric_version(value.get("version")),
                "parts": [],
                "kind": "software",
                "description": "",
                "status": "active",
                "automation": {"recipes": [], "profiles": {}},
                "legacy_source": "ProjectDock",
            }
        return None, None

    def discover(self, root_path):
        root = Path(self.store.root_path(root_path)).resolve()
        path, data = self.source(root)
        if not path:
            return {
                "found": False,
                "name": root.name,
                "message": "No se ha encontrado .project/projectbench.json ni un manifiesto de ProjectDock.",
            }
        try:
            manifest = ProjectManifest.model_validate(data)
        except ValidationError as exc:
            raise DomainError(
                "metadata_invalid", "El manifiesto no cumple el formato de ProjectBench.", 409
            ) from exc
        return {
            "found": True,
            "name": manifest.name,
            "kind": manifest.kind,
            "content_types": manifest.content_types or [manifest.kind],
            "classification": project_classification(
                {
                    "root_path": str(root),
                    "kind": manifest.kind,
                    "metadata": {
                        "content_types": manifest.content_types,
                        **(
                            {"classification": manifest.classification.model_dump()}
                            if manifest.classification
                            else {}
                        ),
                    },
                },
                [
                    {
                        "kind": part.kind,
                        "metadata": {"classification": part.classification.model_dump()}
                        if part.classification
                        else {},
                    }
                    for part in manifest.parts
                ],
            ),
            "description": manifest.description,
            "version": manifest.version.model_dump() if manifest.version else None,
            "parts": len(manifest.parts),
            "source": str(path.relative_to(root)),
        }

    def versions(self, project, root):
        candidates, warnings = [], []
        git = {"repository": False, "head": None, "branch": None, "describe": None, "dirty": False}
        tracked = set()
        try:
            result = self.tools.git_command(root, "rev-parse", "--verify", "HEAD")
            if result.returncode == 0:
                git.update(
                    repository=True,
                    head=result.stdout.strip(),
                    branch=self.tools.git_command(
                        root, "symbolic-ref", "--short", "--quiet", "HEAD"
                    ).stdout.strip(),
                    describe=self.tools.git_command(
                        root, "describe", "--tags", "--always", "--dirty"
                    ).stdout.strip(),
                )
                git["dirty"] = bool(
                    self.tools.git_command(root, "status", "--porcelain", "--untracked-files=no").stdout
                )
                tracked = set(self.tools.git_command(root, "ls-files", "-z").stdout.split("\x00"))
                for tag in self.tools.git_command(root, "tag", "--points-at", "HEAD").stdout.splitlines():
                    version = numeric_version(tag)
                    candidates.append(
                        {
                            "source": "Git · etiqueta en HEAD: " + tag,
                            "raw": tag,
                            "version": version,
                            "valid": bool(version),
                            "scope": "project",
                            "target_id": project["id"],
                            "origin": "HEAD",
                            "tracked": True,
                            "priority": 0,
                        }
                    )
                nearest = self.tools.git_command(root, "describe", "--tags", "--abbrev=0").stdout.strip()
                if nearest and not any(row["raw"] == nearest for row in candidates):
                    version = numeric_version(nearest)
                    candidates.append(
                        {
                            "source": "Git · etiqueta anterior: " + nearest,
                            "raw": nearest,
                            "version": version,
                            "valid": bool(version),
                            "scope": "history",
                            "target_id": None,
                            "origin": "ancestor",
                            "tracked": True,
                            "priority": 9,
                        }
                    )
        except DomainError as exc:
            warnings.append(exc.message)
        known = {
            "version",
            "version.txt",
            ".version",
            "pyproject.toml",
            "package.json",
            "cargo.toml",
            "pom.xml",
            "setup.cfg",
            "cmakelists.txt",
            "version.json",
            "version.py",
            "__version__.py",
            "__init__.py",
            "version.h",
            "version.hpp",
        }
        paths = {path for path in tracked if path and Path(path).name.lower() in known}
        paths.update(
            name
            for name in (
                "VERSION",
                "VERSION.txt",
                ".version",
                "pyproject.toml",
                "package.json",
                "Cargo.toml",
                "pom.xml",
                "setup.cfg",
                "CMakeLists.txt",
                "version.json",
            )
            if (root / name).is_file()
        )
        for name in (".project/projectbench.json", ".project/project.json"):
            if (root / name).is_file():
                paths.add(name)
        configured = []
        specifications = {}
        try:
            _, manifest = self.source(root)
            configured = manifest.get("version_sources", []) if manifest else []
            if not isinstance(configured, list):
                configured = []
            specifications = {item["path"]: item for item in configured
                              if isinstance(item, dict) and isinstance(item.get("path"), str)}
            configured = [item if isinstance(item, str) else item.get("path")
                          for item in configured if isinstance(item, (str, dict))]
            configured = [item for item in configured if isinstance(item, str)]
            paths.update(configured)
            for hint in manifest.get("imported_versions", []) if manifest else []:
                if not isinstance(hint, dict) or hint.get("version") is None:
                    continue
                part_path = hint.get("part_path")
                part = next((p for p in project.get("parts", []) if p["relative_path"] == part_path), None)
                version = numeric_version(hint["version"])
                candidates.append({"source": ".project · versión importada" + (" · " + str(part_path) if part_path else ""),
                                   "raw": hint["version"], "version": version, "valid": bool(version),
                                   "scope": "part" if part else "other" if part_path else "project",
                                   "target_id": part["id"] if part else None if part_path else project["id"],
                                   "part_name": part["name"] if part else None,
                                   "origin": "Archivo de trabajo", "tracked": False, "priority": 1})
            for portable_part in manifest.get("parts", []) if manifest else []:
                if not isinstance(portable_part, dict) or portable_part.get("version") is None:
                    continue
                part = next(
                    (
                        p
                        for p in project.get("parts", [])
                        if p["relative_path"].casefold()
                        == str(portable_part.get("relative_path", "")).casefold()
                    ),
                    None,
                )
                version = numeric_version(portable_part["version"])
                candidates.append(
                    {
                        "source": ".project · " + str(portable_part.get("relative_path", "parte")),
                        "raw": portable_part["version"],
                        "version": version,
                        "valid": bool(version),
                        "scope": "part" if part else "other",
                        "target_id": part["id"] if part else None,
                        "part_name": part["name"] if part else portable_part.get("name"),
                        "origin": "Archivo de trabajo",
                        "tracked": ".project/projectbench.json" in tracked,
                        "priority": 1,
                    }
                )
        except DomainError as exc:
            warnings.append(exc.message)
        ordered = sorted(paths, key=lambda p: (0 if p in configured else 1 if p.startswith(".project/") else 2, len(Path(p).parts), p))[
            :40
        ]
        for relative in ordered:
            path = (root / relative).resolve()
            if not path.is_relative_to(root) or not path.is_file() or path.stat().st_size > 1024 * 1024:
                continue
            scopes = sorted(
                (
                    part
                    for part in project.get("parts", [])
                    if path.is_relative_to((root / part["relative_path"]).resolve())
                ),
                key=lambda p: len(p["relative_path"]),
                reverse=True,
            )
            part = scopes[0] if scopes else None
            scope = (
                "part"
                if part
                else "project"
                if len(Path(relative).parts) == 1
                or relative.startswith((".project/", "src/"))
                or relative in configured
                else "other"
            )
            target = part["id"] if part else project["id"] if scope == "project" else None
            sources = [("Archivo de trabajo", path.read_text(encoding="utf-8-sig", errors="replace"))]
            if relative in tracked and git["head"]:
                at_head = self.tools.git_command(root, "show", "HEAD:" + relative)
                if at_head.returncode == 0 and at_head.stdout != sources[0][1]:
                    sources.append(("HEAD", at_head.stdout))
            seen = set()
            for origin, text in sources:
                raw = file_version(relative, text, specifications.get(relative))
                try:
                    encoded = encode(raw)
                except (TypeError, ValueError):
                    warnings.append(relative + ": formato de version no compatible.")
                    continue
                if raw is None or encoded in seen:
                    continue
                seen.add(encoded)
                version = numeric_version(raw)
                candidates.append(
                    {
                        "source": relative + (" @ HEAD" if origin == "HEAD" else ""),
                        "raw": raw,
                        "version": version,
                        "valid": bool(version),
                        "scope": scope,
                        "target_id": target,
                        "part_name": part["name"] if part else None,
                        "origin": origin,
                        "tracked": relative in tracked,
                        "priority": -1 if relative in configured else 1 if relative.startswith(".project/") else 2,
                    }
                )
        active = [
            row
            for row in candidates
            if row["valid"]
            and row["scope"] == "project"
            and row["origin"] != "HEAD"
            or row["valid"]
            and row["scope"] == "project"
            and row["priority"] == 0
        ]
        versions = {encode(row["version"]) for row in active}
        proposed = min(active, key=lambda row: row["priority"])["version"] if len(versions) == 1 else None
        # Keep release qualifiers visible; the manual uint8 version remains independent.
        working = [row for row in active if row["origin"] == "Archivo de trabajo"
                   and isinstance(row["raw"], str) and not row["source"].startswith(".project/")]
        explicit = [row for row in working if row["priority"] == -1]
        preferred = explicit or working or active
        raw_versions = {str(row["raw"]).strip().removeprefix("v").removeprefix("V")
                        for row in preferred if isinstance(row["raw"], str)}
        detected = next(iter(raw_versions)) if len(raw_versions) == 1 else None
        return {
            "registered": project.get("version"),
            "proposed": proposed,
            "detected": detected,
            "release_conflict": len(raw_versions) > 1,
            "conflict": len(versions) > 1,
            "candidates": candidates,
            "git": git,
            "warnings": warnings,
        }

    def view(self, project_id):
        project, root = self.tools.root(project_id)
        try:
            source, data = self.source(root)
            file = {
                "exists": source is not None,
                "path": str(source.relative_to(root)) if source else ".project/projectbench.json",
                "data": data,
            }
        except DomainError as exc:
            file = {"exists": True, "path": ".project/projectbench.json", "error": exc.message, "data": None}
        return {"versions": self.versions(project, root), "manifest": file, "revision": project["revision"]}

    safe_automation = staticmethod(safe_automation)

    def load_assembly(self, connection, project_id, requirements):
        parts = {part["relative_path"].casefold(): part["id"]
                 for part in self.store._project(connection, project_id)["parts"]}
        for requirement in requirements:
            part_path = requirement.get("part_path")
            require(not part_path or part_path.casefold() in parts, "assembly_part",
                    "Una pieza de la lista de ensamblaje apunta a una parte inexistente.", 409)
            data = VariantCreate.model_validate(requirement["component"])
            values = data.model_dump(mode="json")
            identity = "part_number" if values["part_number"] else "name"
            variant = None
            for row in connection.execute(f"SELECT id FROM variants WHERE lower({identity})=lower(?)", (values[identity],)):
                candidate = self.store.get(connection, "variants", row["id"])
                if (candidate["manufacturer"].casefold() == values["manufacturer"].casefold()
                        and candidate["package"].casefold() == values["package"].casefold()
                        and encode(candidate["specs"]) == encode(values["specs"])):
                    variant = candidate
                    break
            if variant is None:
                variant = self.store._create_variant(connection, data)
            part_id = parts.get(part_path.casefold()) if part_path else None
            old = connection.execute("SELECT id FROM material_needs WHERE project_id=? AND part_id IS ? AND variant_id=?",
                                     (project_id, part_id, variant["id"])).fetchone()
            timestamp = now()
            if old:
                connection.execute("UPDATE material_needs SET quantity=?,notes=?,updated_at=? WHERE id=?",
                                   (requirement["quantity"], requirement["notes"], timestamp, old[0]))
                self.store.event(connection, "need.updated", "need", old[0], {"project_id": project_id})
            else:
                # Importing a requirement never creates an inventory movement.
                from .store import insert
                key = str(uuid.uuid4())
                item = NeedCreate(variant_id=variant["id"], part_id=part_id,
                                  quantity=requirement["quantity"], notes=requirement["notes"])
                insert(connection, "material_needs", {"id": key, "project_id": project_id,
                                                      **item.model_dump(), "created_at": timestamp,
                                                      "updated_at": timestamp})
                self.store.event(connection, "need.created", "need", key, {"project_id": project_id})

    def build(self, project_id, action, request):
        project, root = self.tools.root(project_id)
        require(
            project["revision"] == request.expected_revision,
            "revision_conflict",
            "El proyecto ha cambiado. Vuelve a cargar los metadatos.",
            409,
        )
        target = self.target(root)
        existing = read_document(target) if target.is_file() else {}
        digest = hashlib.sha256(target.read_bytes()).hexdigest() if target.is_file() else None
        if action == "write":
            require(
                not existing or existing.get("format") == "projectbench.project",
                "metadata_foreign",
                "Ese archivo no pertenece a ProjectBench; se conserva sin cambios.",
                409,
            )
            with self.store.db.transaction(False) as connection:
                manifest = ProjectFiles(self.store).manifest(connection, project, existing)
            if request.version_sources is not None:
                manifest["version_sources"] = [item if isinstance(item, str) else item.model_dump()
                                               for item in request.version_sources]
            source = target
        else:
            source, manifest = self.source(root)
            require(source is not None, "metadata_missing", "No hay metadatos .project que cargar.", 409)
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            if manifest.get("legacy_source") == "ProjectDock":
                manifest["automation"] = project["metadata"].get(
                    "automation", {"recipes": [], "profiles": {}}
                )
        publication_file = root / ".web/publication.json"
        if publication_file.exists():
            publication = read_document(publication_file)
            require(publication.get("project_id") == manifest.get("id"),
                    "publication_identity", "La identidad de .project y .web debe coincidir; revisa la incorporación.", 409)
        try:
            model = ProjectManifest.model_validate(manifest)
            config = ToolConfiguration(expected_revision=project["revision"], **model.automation)
            for part in model.parts:
                self.store.part_path(str(root), part.relative_path)
            require(
                len({part.relative_path.casefold() for part in model.parts}) == len(model.parts),
                "duplicate_parts",
                "Las rutas de partes deben ser unicas.",
                409,
            )
            by_id = {part.id: part for part in model.parts if part.id}
            require(len(by_id) == sum(part.id is not None for part in model.parts),
                    "metadata_part_id", "Las identidades de las partes deben ser únicas.", 409)
            for part in model.parts:
                seen, parent = {part.id} if part.id else set(), part.parent_id
                while parent:
                    require(parent in by_id and parent not in seen, "metadata_parent",
                            "La jerarquía de partes contiene un ciclo o una parte superior desconocida.", 409)
                    seen.add(parent)
                    parent = by_id[parent].parent_id
            scopes = {part.relative_path.casefold() for part in model.parts}
            scopes.update(part["relative_path"].casefold() for part in project["parts"])
            required_components = set()
            for need in model.assembly:
                require(not need.part_path or need.part_path.casefold() in scopes, "assembly_part",
                        "La lista de ensamblaje apunta a una parte inexistente.", 409)
                component = need.component
                identity = (need.part_path.casefold() if need.part_path else None,
                            (component.part_number or component.name).casefold(),
                            component.manufacturer.casefold(), component.package.casefold(),
                            encode(component.specs.model_dump()))
                require(identity not in required_components, "duplicate_assembly",
                        "La lista repite la misma variante en el mismo ámbito.", 409)
                required_components.add(identity)
        except (ValidationError, TypeError) as exc:
            raise DomainError(
                "metadata_invalid", "Los metadatos o las recetas no cumplen el formato esperado.", 409
            ) from exc
        return (
            {
                "project_id": project_id,
                "revision": project["revision"],
                "part_revisions": {part["id"]: part["revision"] for part in project["parts"]},
                "source": str(source.relative_to(root)),
                "digest": digest,
                "manifest": model.model_dump(by_alias=True),
                "action": action,
                "hardware_revision": hashlib.sha256(encode(self.store.materials(project_id)).encode()).hexdigest(),
            },
            project,
            root,
            config,
        )

    def preview(self, project_id, action, request):
        payload, _, _, _ = self.build(project_id, action, request)
        return {
            "plan": payload,
            "confirmation_token": self.store.confirmations.issue("project-metadata-" + action, payload),
            "expires_in": 300,
        }

    def apply(self, project_id, action, request, key, confirmation):
        rollback = {"written": False, "target": None, "prior": None}
        logical = {"project_id": project_id, "action": action, "request": request.model_dump()}

        def execute(connection):
            payload, project, root, config = self.build(project_id, action, request)
            self.store.confirmations.verify(confirmation, "project-metadata-" + action, payload)
            target = self.target(root)
            if action == "write":
                rollback.update(target=target, prior=target.read_bytes() if target.is_file() else None)
                target.parent.mkdir(parents=True, exist_ok=True)
                temporary = target.with_name(".projectbench-" + uuid.uuid4().hex + ".tmp")
                try:
                    with temporary.open("x", encoding="utf-8") as stream:
                        stream.write(json.dumps(payload["manifest"], ensure_ascii=False, indent=2) + "\n")
                        stream.flush()
                        os.fsync(stream.fileno())
                    replace_file(temporary, target)
                    rollback["written"] = True
                finally:
                    temporary.unlink(missing_ok=True)
                self.store.event(
                    connection,
                    "project.metadata.written",
                    "project",
                    project_id,
                    {"path": ".project/projectbench.json"},
                )
                ProjectFiles.adopt(connection, project_id, target)
                return {"written": True, "path": ".project/projectbench.json"}
            manifest = payload["manifest"]
            metadata = {
                **project["metadata"],
                "portable_id": manifest["id"] or project_id,
                "content_types": manifest.get("content_types") or [manifest["kind"]],
                "automation": config.model_dump(exclude={"expected_revision"}),
                "classification": manifest.get("classification")
                or record_classification(
                    {
                        "root_path": str(root),
                        "kind": manifest["kind"],
                        "metadata": {"content_types": manifest.get("content_types", [])},
                    }
                ),
            }
            self.store._update(
                connection,
                "projects",
                project_id,
                ProjectUpdate(
                    expected_revision=project["revision"],
                    metadata=metadata,
                    **{field: manifest[field] for field in ("name", "kind", "status", "description")},
                ),
            )
            existing = {part["relative_path"].casefold(): part for part in project["parts"]}
            loaded_parts = {}
            for part in manifest["parts"]:
                values = {field: part[field] for field in ("name", "kind", "description", "relative_path")}
                classification = part.get("classification") or record_classification({"kind": part["kind"]})
                old = existing.get(part["relative_path"].casefold())
                if old:
                    loaded_parts[part["id"]] = old["id"]
                    self.store._update(
                        connection,
                        "parts",
                        old["id"],
                        PartUpdate(
                            expected_revision=old["revision"],
                            metadata={
                                **old["metadata"],
                                **({"portable_id": part["id"]} if part["id"] else {}),
                                "classification": classification,
                            },
                            **values,
                        ),
                    )
                else:
                    created_part = self.store._create_part(
                        connection,
                        project_id,
                        PartCreate(
                            **values,
                            metadata={
                                **({"portable_id": part["id"]} if part["id"] else {}),
                                "classification": classification,
                            },
                        ),
                    )
                    loaded_parts[part["id"]] = created_part["id"]
            for part in manifest["parts"]:
                if part["id"]:
                    connection.execute("UPDATE parts SET parent_id=? WHERE id=?",
                                       (loaded_parts.get(part.get("parent_id")), loaded_parts[part["id"]]))
            self.load_assembly(connection, project_id, manifest["assembly"])
            if manifest.get("workspace") is not None:
                loaded = self.store._project(connection, project_id)
                self.store._update(connection, "projects", project_id,
                                   ProjectUpdate(expected_revision=loaded["revision"],
                                                 metadata={**loaded["metadata"], "workspace": manifest["workspace"]}))
            if target.is_file():
                ProjectFiles.adopt(connection, project_id, target)
                state = ProjectFiles.status(connection, project_id)
                state["version_hints"] = [{"part_path": None, "version": manifest["version"]}] + [
                    {"part_path": part["relative_path"], "version": part["version"]} for part in manifest["parts"]]
                ProjectFiles.save_status(connection, project_id, state)
            self.store.event(
                connection,
                "project.metadata.loaded",
                "project",
                project_id,
                {"path": payload["source"], "parts": len(manifest["parts"])},
            )
            return {"loaded": True, "versions_unchanged": True, "parts": len(manifest["parts"]), "assembly_requirements": len(manifest["assembly"]), "stock_changed": False}

        try:
            return self.store._operation(key, "project-metadata-" + action, logical, execute)
        except BaseException:
            if rollback["written"]:
                target = rollback["target"]
                if rollback["prior"] is None:
                    target.unlink(missing_ok=True)
                else:
                    target.write_bytes(rollback["prior"])
            raise
