"""Project composition, extensible sections and immutable local stable markers."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import uuid
from pathlib import Path, PurePosixPath

from .database import encode, now
from .errors import DomainError, require
from .folder_icons import apply_folder_icons
from .models import ProjectUpdate, WorkspaceConfig
from .project_files import ProjectFiles, atomic_json

SECTION_DEFAULTS = [
    ("docs", "Documentación común", ".docs", "explorer", "docs"),
    ("api", "API", ".docs/api", "document", "api"),
    ("cli", "Comandos / CLI", ".docs/cli", "document", "cli"),
    ("protocols", "Protocolos", ".docs/protocols", "explorer", "protocols"),
    ("guides", "Guías", ".docs/guides", "explorer", "guides"),
    ("media", "Medios", ".docs/media", "gallery", "media"),
    ("utilities", "Utilidades comunes", ".tools", "explorer", "tools"),
    ("data", "Datos", ".data", "table", "data"),
]
RESERVED = {".git", ".venv", "node_modules", ".project", ".hardware"}


def digest(content):
    return hashlib.sha256(content).hexdigest()


def preserve_environment_secrets(portable, local):
    result = json.loads(encode(portable))

    def retain(target, source):
        target["environment"] = {
            **target.get("environment", {}),
            **{
                key: value
                for key, value in source.get("environment", {}).items()
                if re.search(r"secret|token|password|api.?key", key, re.IGNORECASE)
            },
        }

    recipes = {r["name"]: r for r in local.get("recipes", [])}
    for recipe in result.get("recipes", []):
        retain(recipe, recipes.get(recipe["name"], {}))
    for name, profile in result.get("profiles", {}).items():
        retain(profile, local.get("profiles", {}).get(name, {}))
    return result


def inside(root, relative, allow_root=False):
    value = relative.replace("\\", "/")
    path = PurePosixPath(value)
    require(
        not path.is_absolute()
        and ".." not in path.parts
        and ":" not in value
        and "\0" not in value
        and (allow_root or str(path) != "."),
        "workspace_path",
        "Indica una ruta relativa dentro del proyecto.",
    )
    target = root / str(path)
    current = root
    for part in path.parts:
        current = current / part
        require(
            not current.is_symlink()
            and not (
                current.exists()
                and getattr(current.stat(follow_symlinks=False), "st_file_attributes", 0) & 0x400
            ),
            "workspace_path",
            "Las rutas de estructura no pueden atravesar enlaces o uniones.",
            403,
        )
    require(
        target.resolve().is_relative_to(root) and not target.is_symlink(),
        "workspace_path",
        "La ruta debe permanecer dentro del proyecto y no ser un enlace.",
        403,
    )
    return target


class ProjectStructure:
    def __init__(self, store, tools):
        self.store, self.tools = store, tools

    def context(self, project_id):
        project = self.store.project(project_id)
        root = Path(project["root_path"]).resolve()
        require(root.is_dir(), "missing_root", "La carpeta del proyecto no está disponible.", 404)
        config = WorkspaceConfig.model_validate(project["metadata"].get("workspace", {}))
        return project, root, config

    @staticmethod
    def common_files(root):
        result = []
        docs = inside(root, ".docs")
        if docs.is_dir():
            for directory, folders, files in os.walk(docs, followlinks=False):
                folders[:] = [
                    f
                    for f in folders
                    if not f.startswith(".")
                    and not (Path(directory) / f).is_symlink()
                    and not getattr(
                        (Path(directory) / f).stat(follow_symlinks=False), "st_file_attributes", 0
                    )
                    & 0x400
                ]
                for name in sorted(files):
                    path = Path(directory) / name
                    if path.is_symlink() or path.suffix.lower() not in {
                        ".md",
                        ".txt",
                        ".json",
                        ".csv",
                        ".yaml",
                        ".yml",
                    }:
                        continue
                    if re.search(r"password|credential|secret", name, re.IGNORECASE):
                        continue
                    inside(root, path.relative_to(root).as_posix())
                    result.append(path.relative_to(root).as_posix())
                    if len(result) >= 500:
                        return result
        return result

    def validate(self, project, root, config):
        for collection in (config.repositories, config.sections, config.contracts, config.pending_materials):
            keys = [item.id for item in collection]
            require(len(keys) == len(set(keys)), "duplicate_workspace_id", "Hay identificadores duplicados.")
        paths = [
            str(PurePosixPath(r.relative_path.replace("\\", "/"))).casefold() for r in config.repositories
        ]
        require(len(paths) == len(set(paths)), "duplicate_repository", "Dos repositorios usan la misma ruta.")
        roots = [inside(root, r.relative_path, True).resolve() for r in config.repositories]
        require(
            not any(
                a != b and (a.is_relative_to(b) or b.is_relative_to(a))
                for index, a in enumerate(roots)
                for b in roots[index + 1 :]
            ),
            "repository_overlap",
            "Los repositorios vinculados no pueden contenerse entre sí. Usa un repositorio único con varias partes o vincula los repositorios independientes.",
        )
        parts = {p["metadata"].get("portable_id", p["id"]) for p in project["parts"]}
        repositories = {r.id for r in config.repositories}
        contracts = {c.id for c in config.contracts}
        from .folder_icons import ASSETS

        standard_icons = json.loads((ASSETS / "catalog.json").read_text(encoding="utf-8"))["paths"]
        section_icons = {}
        for repository in config.repositories:
            target = inside(root, repository.relative_path, True)
            require(target.is_dir(), "repository_missing", "La carpeta del repositorio no existe.")
            require(
                not (set(repository.part_ids) - parts), "part_missing", "Una parte no pertenece al proyecto."
            )
            require(not (set(repository.protocols) - contracts), "contract_missing", "Protocolo desconocido.")
            require(
                not any(
                    p.casefold() in {".project", ".docs", ".hardware", ".tools", ".data"}
                    for p in PurePosixPath(repository.relative_path.replace("\\", "/")).parts
                ),
                "repository_scope",
                "Los repositorios no pueden ser carpetas globales del proyecto.",
            )
            self.url(repository.url)
            for url in repository.downloads.values():
                self.url(url)
        for section in config.sections:
            target = inside(root, section.path)
            normalized = str(PurePosixPath(section.path.replace("\\", "/"))).casefold()
            expected_icon = standard_icons.get(normalized, section_icons.get(normalized))
            require(
                expected_icon is None or expected_icon == section.icon,
                "section_icon",
                "Las carpetas estándar y las vistas de una misma carpeta deben conservar su icono común.",
            )
            section_icons[normalized] = section.icon
            first = PurePosixPath(section.path.replace("\\", "/")).parts[0]
            require(
                first.startswith(".") and first.casefold() not in RESERVED | {".agents"},
                "section_scope",
                "La sección debe usar una carpeta global propia, distinta de Git o metadatos.",
            )
            for repository in config.repositories:
                repo = inside(root, repository.relative_path, True)
                require(
                    repo == root or not target.resolve().is_relative_to(repo),
                    "section_scope",
                    "La documentación global debe quedar fuera de los repositorios internos.",
                )
            rules = section.rules
            require(
                not (set(rules) - {"entry", "extensions", "columns", "required", "template"}),
                "section_rules",
                "La sección contiene reglas no reconocidas.",
            )
            if "entry" in rules:
                require(isinstance(rules["entry"], str), "section_rules", "entry debe ser una ruta.")
                entry = inside(root, f"{section.path}/{rules['entry']}")
                require(
                    entry.resolve().is_relative_to(target.resolve()),
                    "section_rules",
                    "El archivo inicial sale de la sección.",
                )
            for key in ("extensions", "columns", "required"):
                if key in rules:
                    require(
                        isinstance(rules[key], list) and all(isinstance(v, str) for v in rules[key]),
                        "section_rules",
                        f"{key} debe ser una lista de textos.",
                    )
            if "template" in rules:
                require(
                    isinstance(rules["template"], str) and len(rules["template"]) <= 262144,
                    "section_rules",
                    "La plantilla debe ser texto de tamaño admitido.",
                )
        for contract in config.contracts:
            target = inside(root, contract.path)
            require(
                target.resolve().is_relative_to((root / ".docs").resolve()),
                "contract_path",
                "La especificación común debe estar en .docs.",
            )
            for repository_id, relative in contract.implementations.items():
                require(
                    repository_id in repositories,
                    "repository_missing",
                    "El contrato referencia otro repositorio.",
                )
                repo = next(r for r in config.repositories if r.id == repository_id)
                inside(inside(root, repo.relative_path, True), relative)
        for material in config.pending_materials:
            require(
                material.part_id is None or material.part_id in parts, "part_missing", "Parte desconocida."
            )
            self.url(material.supplier_url)
        return config

    @staticmethod
    def url(value):
        if value:
            from urllib.parse import urlsplit

            parsed = urlsplit(value)
            require(
                parsed.scheme in {"https", "http"}
                and bool(parsed.hostname)
                and not parsed.username
                and not parsed.password,
                "workspace_url",
                "Usa una URL HTTP/HTTPS sin credenciales.",
            )

    def discover(self, project_id):
        project, root, config = self.context(project_id)
        registered = {r.relative_path.casefold() for r in config.repositories}
        result = []
        # Two levels only: never recurse into repositories, environments or auxiliary directories.
        candidates = [root]
        for folder in sorted(root.iterdir()):
            if (
                folder.is_dir()
                and not folder.is_symlink()
                and folder.resolve().is_relative_to(root)
                and not folder.name.startswith(".")
                and folder.name not in {"node_modules", "Archived"}
            ):
                candidates.append(folder)
        for folder in candidates:
            if (
                not (folder / ".git").exists()
                or folder.is_symlink()
                or not folder.resolve().is_relative_to(root)
            ):
                continue
            relative = folder.relative_to(root).as_posix() if folder != root else "."
            if relative.casefold() not in registered:
                result.append(
                    {"name": project["name"] if relative == "." else folder.name, "relative_path": relative}
                )
        return result

    def observation(self, root, repository, global_paths=()):
        path = inside(root, repository.relative_path, True)
        value = {
            "id": repository.id,
            "name": repository.name,
            "relative_path": repository.relative_path,
            "version": repository.version,
            "available": path.is_dir(),
            "commit": None,
            "branch": "",
            "dirty": False,
            "error": None,
            "protocols": repository.protocols,
        }
        if not path.is_dir():
            value["error"] = "Carpeta no disponible"
            return value
        try:
            top = self.tools.git_command(path, "rev-parse", "--show-toplevel")
            require(
                top.returncode == 0 and Path(top.stdout.strip()).resolve() == path,
                "repository_root",
                "La carpeta no es la raíz de un repositorio Git.",
                409,
            )
            head = self.tools.git_command(path, "rev-parse", "--verify", "HEAD")
            value["commit"] = head.stdout.strip() if head.returncode == 0 else None
            value["branch"] = self.tools.git_command(
                path, "symbolic-ref", "--quiet", "--short", "HEAD"
            ).stdout.strip()
            status = self.tools.git_command(path, "status", "--porcelain=v1", "-z")
            require(status.returncode == 0, "git_status", "No se pudo consultar el estado Git.", 409)
            records = status.stdout.split("\0")
            # Global project folders are controlled by Save Stable in legacy root repositories.
            global_roots = {".project", ".docs", ".hardware", ".tools", ".data", ".version"}
            global_roots.update(PurePosixPath(p).parts[0] for p in global_paths)
            changed, index = [], 0
            while index < len(records):
                row = records[index]
                index += 1
                if len(row) < 3:
                    continue
                names = [row[3:]]
                if "R" in row[:2] or "C" in row[:2]:
                    names.append(records[index] if index < len(records) else "")
                    index += 1
                if repository.relative_path != "." or any(n.split("/")[0] not in global_roots for n in names):
                    changed.append(row)
            value["dirty"] = bool(changed)
            value["detected_version"] = self.tools.git_command(
                path, "describe", "--tags", "--always"
            ).stdout.strip()
        except (DomainError, OSError) as exc:
            value["error"] = str(exc)
        return value

    def view(self, project_id):
        project, root, config = self.context(project_id)
        observed = [self.observation(root, r, [s.path for s in config.sections]) for r in config.repositories]
        index, version_error = self.version_index(root)
        latest = index["markers"][-1] if index["markers"] else None
        previous = {r["id"]: r for r in latest.get("repositories", [])} if latest else {}
        differences = [
            r["id"]
            for r in observed
            if r["dirty"]
            or r["error"]
            or r["commit"] != previous.get(r["id"], {}).get("commit")
            or r["version"] != previous.get(r["id"], {}).get("version")
            or r["protocols"] != previous.get(r["id"], {}).get("protocols")
        ]
        differences.extend(set(previous) - {r["id"] for r in observed})
        global_differences, comparison_error = [], None
        if latest:
            try:
                global_differences = [
                    f["path"] for f in self.marker(project_id, latest["id"])["files"] if f["changed"]
                ]
            except (DomainError, OSError, ValueError) as exc:
                comparison_error = str(exc)
        events = []
        with self.store.db.transaction(False) as connection:
            for row in connection.execute(
                "SELECT payload,created_at FROM events WHERE entity_id=? AND action='project.repository.observed' ORDER BY sequence DESC LIMIT 50",
                (project_id,),
            ):
                events.append({**json.loads(row["payload"]), "created_at": row["created_at"]})
        return {
            "revision": project["revision"],
            "common_files": self.common_files(root),
            "workspace": config.model_dump(by_alias=True),
            "repositories": observed,
            "candidates": self.discover(project_id),
            "markers": index["markers"],
            "version_error": version_error,
            "differences": differences,
            "events": events,
            "metadata_sync": project["metadata_sync"],
            "latest_stable": latest,
            "global_differences": global_differences,
            "comparison_error": comparison_error,
            "tracking_pending": [
                r for r in self.tools.runs(project_id) if r.get("project_tracking", {}).get("pending")
            ],
        }

    def edit(self, project_id, data):
        project, root, _ = self.context(project_id)
        config = self.validate(project, root, data.workspace)
        value = config.model_dump(by_alias=True, mode="json")
        self.store.update(
            "projects",
            project_id,
            ProjectUpdate(
                expected_revision=data.expected_revision, metadata={**project["metadata"], "workspace": value}
            ),
        )
        return self.view(project_id)

    def link_material(self, project_id, data):
        from .store import insert

        with self.store.write() as connection:
            project = self.store._project(connection, project_id)
            require(
                project["revision"] == data.expected_revision,
                "revision_conflict",
                "La ficha cambió; recarga.",
                409,
            )
            config = WorkspaceConfig.model_validate(project["metadata"].get("workspace", {}))
            material = next((m for m in config.pending_materials if m.id == data.material_id), None)
            require(material, "material_missing", "La necesidad pendiente ya no existe.", 404)
            self.store.get(connection, "variants", data.variant_id)
            part = next(
                (
                    p
                    for p in project["parts"]
                    if p["metadata"].get("portable_id", p["id"]) == material.part_id
                ),
                None,
            )
            part_id = part["id"] if part else None
            previous = connection.execute(
                "SELECT id,quantity FROM material_needs WHERE project_id=? AND part_id IS ? AND variant_id=?",
                (project_id, part_id, data.variant_id),
            ).fetchone()
            quantity = material.quantity + (previous["quantity"] if previous else 0)
            require(quantity <= 9_223_372_036_854_775_807, "quantity_overflow", "Cantidad fuera de rango.")
            need_id = previous["id"] if previous else str(uuid.uuid4())
            if previous:
                connection.execute(
                    "UPDATE material_needs SET quantity=?,updated_at=? WHERE id=?", (quantity, now(), need_id)
                )
            else:
                insert(
                    connection,
                    "material_needs",
                    {
                        "id": need_id,
                        "project_id": project_id,
                        "part_id": part_id,
                        "variant_id": data.variant_id,
                        "quantity": quantity,
                        "notes": material.notes,
                        "created_at": now(),
                        "updated_at": now(),
                    },
                )
            config.pending_materials = [m for m in config.pending_materials if m.id != material.id]
            self.store._update(
                connection,
                "projects",
                project_id,
                ProjectUpdate(
                    expected_revision=project["revision"],
                    metadata={**project["metadata"], "workspace": config.model_dump(by_alias=True)},
                ),
            )
            self.store.event(
                connection, "need.created", "need", need_id, {"project_id": project_id, "quantity": quantity}
            )
        return {"linked": True, "need_id": need_id, "stock_changed": False}

    def prepare_plan(self, project_id, data):
        project, root, config = self.context(project_id)
        require(
            project["revision"] == data.expected_revision,
            "revision_conflict",
            "La ficha cambió; recarga.",
            409,
        )
        allowed = {
            ".project",
            ".docs",
            ".docs/api",
            ".docs/cli",
            ".docs/protocols",
            ".docs/guides",
            ".docs/media",
            ".hardware",
            ".tools",
            ".data",
            *(s.path for s in config.sections),
        }
        folders = list(dict.fromkeys([".project", *data.folders]))
        for folder in folders:
            require(folder in allowed, "structure_folder", "La carpeta no es un ámbito configurado.")
            target = inside(root, folder)
            require(
                not target.exists() or target.is_dir(),
                "structure_collision",
                "Un archivo ocupa la carpeta solicitada.",
                409,
            )
        manifest = root / ".project/projectbench.json"
        legacy = inside(root, ".version")
        legacy_value = (
            legacy.read_text(encoding="utf-8-sig").strip()
            if legacy.is_file() and legacy.stat().st_size < 4096
            else ""
        )
        legacy_version = (
            legacy_value if re.fullmatch(r"[vV]?\d+\.\d+\.\d+(?:[-+][\w.+-]+)?", legacy_value) else None
        )
        return {
            "project_id": project_id,
            "revision": project["revision"],
            "root": str(root),
            "folders": folders,
            "preserve_and_migrate_legacy_version": legacy_version,
            "version_digest": digest(legacy.read_bytes()) if legacy.is_file() else None,
            "manifest_digest": digest(manifest.read_bytes()) if manifest.is_file() else None,
        }

    def prepare(self, project_id, data, confirmation):
        plan = self.prepare_plan(project_id, data)
        self.store.confirmations.verify(confirmation, "structure-prepare", plan)
        project, root, config = self.context(project_id)
        for relative in plan["folders"]:
            inside(root, relative).mkdir(parents=True, exist_ok=True)
        if plan["preserve_and_migrate_legacy_version"]:
            old = inside(root, ".version")
            backup = inside(root, ".project/migrations/version-" + digest(old.read_bytes()) + ".txt")
            backup.parent.mkdir(parents=True, exist_ok=True)
            if not backup.exists():
                backup.write_bytes(old.read_bytes())
            atomic_json(
                old,
                {
                    "format": "projectbench.composition",
                    "schema": 1,
                    "project_id": project["metadata"].get("portable_id", project_id),
                    "legacy_version": plan["preserve_and_migrate_legacy_version"],
                    "markers": [],
                },
            )
        existing = {s.id for s in config.sections}
        for key, title, path, view, icon in SECTION_DEFAULTS:
            if (root / path).is_dir() and key not in existing:
                from .models import WorkspaceSection

                config.sections.append(
                    WorkspaceSection(
                        id=key,
                        title=title,
                        path=path,
                        view=view,
                        icon=icon,
                        rules={"entry": "README.md"} if view == "document" else {},
                    )
                )
        config = WorkspaceConfig.model_validate(config.model_dump(by_alias=True))
        # Adopt only exact Git roots already present, without creating or changing any repository.
        if not config.repositories:
            candidates = self.discover(project_id)
            if any(c["relative_path"] == "." for c in candidates):
                candidates = [c for c in candidates if c["relative_path"] == "."]
            for candidate in candidates:
                from .models import RepositoryLink

                config.repositories.append(
                    RepositoryLink(
                        id=str(uuid.uuid4()),
                        name=candidate["name"],
                        relative_path=candidate["relative_path"],
                        purpose="",
                        automation=project["metadata"].get("automation", {"recipes": [], "profiles": {}})
                        if candidate["relative_path"] == "."
                        else {"recipes": [], "profiles": {}},
                    )
                )
        config = WorkspaceConfig.model_validate(config.model_dump(by_alias=True))
        from .models import WorkspaceEdit

        self.edit(project_id, WorkspaceEdit(expected_revision=project["revision"], workspace=config))
        templates = {
            ".docs/api": "# API del proyecto\n\nDocumentar servicios, operaciones, parámetros, respuestas, errores y requisitos de autenticación. No incluir credenciales reales.\n",
            ".docs/cli": "# Comandos y argumentos\n\nDocumentar ejecutables, repositorio propietario, subcomandos, opciones, variables de entorno, códigos de salida e integraciones de terminal.\n",
            ".docs/protocols": "# Protocolos compartidos\n\nCada protocolo tiene una especificación común y referencias a sus implementaciones en los repositorios. Registrar revisión y compatibilidad en Contratos.\n",
            ".docs/guides": "# Guías del proyecto\n\nInstrucciones comunes de instalación, uso y montaje.\n",
        }
        for folder, text in templates.items():
            path = inside(root, folder + "/README.md")
            if folder in plan["folders"] and not path.exists():
                path.write_text(text, encoding="utf-8")
        icons = apply_folder_icons(root)
        return {"prepared": True, "icons": icons, "structure": self.view(project_id)}

    def document(self, project_id, data):
        _project, root, config = self.context(project_id)
        path = inside(root, data.path)
        bases = [inside(root, s.path) for s in config.sections]
        require(
            any(path.resolve().is_relative_to(base.resolve()) and path != base for base in bases),
            "section_document",
            "El archivo debe pertenecer a una sección configurada.",
        )
        require(
            path.suffix.lower() in {".md", ".txt", ".json", ".csv", ".yaml", ".yml"}
            and path.name.lower() not in {"desktop.ini", "materials.json"},
            "section_document",
            "Edita documentos de texto; los materiales se gestionan desde Hardware.",
        )
        require(
            not path.exists() or path.is_file() and path.stat().st_size <= 262144,
            "section_document",
            "El archivo supera el límite de edición.",
        )
        current = digest(path.read_bytes()) if path.is_file() else None
        require(
            current == data.expected_digest,
            "document_changed",
            "El documento cambió; vuelve a cargarlo.",
            409,
        )
        section = max(
            (s for s in config.sections if path.resolve().is_relative_to(inside(root, s.path).resolve())),
            key=lambda s: len(PurePosixPath(s.path).parts),
        )
        if path.suffix.lower() == ".json":
            try:
                parsed = json.loads(data.text)
            except ValueError as exc:
                raise DomainError("document_json", "El documento JSON no es válido.") from exc
            required = section.rules.get("required", [])
            if required:
                rows = parsed if isinstance(parsed, list) else [parsed]
                require(
                    all(isinstance(row, dict) and all(key in row for key in required) for row in rows),
                    "document_fields",
                    "Faltan campos obligatorios de la sección.",
                )
        from .file_io import replace_file

        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(".projectbench-" + uuid.uuid4().hex + ".tmp")
        try:
            temporary.write_text(data.text, encoding="utf-8")
            with self.store.write() as connection:
                require(
                    (digest(path.read_bytes()) if path.is_file() else None) == current,
                    "document_changed",
                    "El documento cambió; vuelve a cargarlo.",
                    409,
                )
                replace_file(temporary, path)
                self.store.event(
                    connection, "project.document.changed", "project", project_id, {"path": data.path}
                )
        finally:
            temporary.unlink(missing_ok=True)
        return {"path": data.path, "digest": digest(path.read_bytes())}

    @staticmethod
    def version_index(root):
        path = inside(root, ".version")
        empty = {"format": "projectbench.composition", "schema": 1, "markers": []}
        if not path.exists():
            return empty, None
        try:
            require(path.stat().st_size <= 10 * 1024 * 1024, "version_size", ".version demasiado grande.")
            value = json.loads(path.read_text(encoding="utf-8-sig"))
            require(
                isinstance(value, dict)
                and value.get("format") == empty["format"]
                and value.get("schema") == 1
                and isinstance(value.get("markers"), list),
                "version_format",
                "El archivo .version usa un formato anterior o desconocido.",
            )
            return value, None
        except (OSError, ValueError, DomainError) as exc:
            return empty, str(exc)

    def snapshot(self, project, root, config, paths):
        require(
            bool(config.repositories),
            "stable_repositories",
            "Registra al menos un repositorio antes de guardar estabilidad.",
        )
        repositories = [
            self.observation(root, r, [s.path for s in config.sections]) for r in config.repositories
        ]
        require(
            all(r["available"] and r["commit"] and not r["dirty"] and not r["error"] for r in repositories),
            "stable_dirty",
            "Hay repositorios sin commit, no disponibles o con código sin confirmar.",
            409,
        )
        require(
            all(r["version"] for r in repositories),
            "stable_versions",
            "Declara la versión completa de cada repositorio.",
        )
        contents, total = {}, 0
        # The portable manifest is synthesized without local credentials or inventory assignments.
        with self.store.db.transaction(False) as connection:
            manifest = ProjectFiles(self.store).manifest(connection, project, {})
        contents[".project/projectbench.json"] = encode(manifest).encode()
        selected = set(paths) | {c.path for c in config.contracts}
        if (root / ".hardware/materials.json").is_file():
            selected.add(".hardware/materials.json")
        for relative in selected:
            path = inside(root, relative)
            allowed = {
                ".docs",
                ".hardware",
                ".tools",
                ".data",
                *(PurePosixPath(s.path).parts[0] for s in config.sections),
            }
            require(
                PurePosixPath(relative).parts[0] in allowed
                and not any(
                    re.search(r"(^\.env$|password|credential|secret|\.pem$|\.key$)", p, re.IGNORECASE)
                    for p in PurePosixPath(relative).parts
                ),
                "snapshot_path",
                "Selecciona archivos comunes; no se incluyen credenciales.",
            )
            require(
                path.is_file() and path.stat().st_size <= 5 * 1024 * 1024,
                "snapshot_file",
                "Falta un archivo seleccionado o supera 5 MiB.",
            )
            total += path.stat().st_size
            require(total <= 20 * 1024 * 1024, "snapshot_size", "La instantánea supera 20 MiB.")
            contents[relative] = path.read_bytes()
        for contract in config.contracts:
            for repository_id in contract.implementations:
                repository = next(r for r in config.repositories if r.id == repository_id)
                require(
                    contract.version in repository.protocols.get(contract.id, []),
                    "protocol_compatibility",
                    "Un componente no declara soporte para la revisión del protocolo.",
                    409,
                )
                implementation = inside(
                    inside(root, repository.relative_path, True), contract.implementations[repository_id]
                )
                require(
                    implementation.is_file(),
                    "protocol_implementation",
                    "Falta un archivo de implementación del contrato.",
                )
        return repositories, {
            path: {"sha256": digest(raw), "content": base64.b64encode(raw).decode()}
            for path, raw in sorted(contents.items())
        }

    def stable_plan(self, project_id, data):
        project, root, config = self.context(project_id)
        require(
            project["revision"] == data.expected_revision,
            "revision_conflict",
            "La ficha cambió; recarga.",
            409,
        )
        index, error = self.version_index(root)
        require(
            not error,
            "version_conflict",
            "Se conserva el .version existente. Revisa su formato antes de guardar estabilidad.",
            409,
        )
        require(
            data.validated, "stable_validation", "Declara explícitamente que has validado esta combinación."
        )
        repositories, files = self.snapshot(project, root, config, data.paths)
        version_file = root / ".version"
        return {
            "project_id": project_id,
            "portable_id": project["metadata"].get("portable_id", project_id),
            "root": str(root),
            "revision": project["revision"],
            "label": data.label,
            "reason": data.reason,
            "evidence": data.evidence,
            "validated": True,
            "repositories": repositories,
            "contracts": [c.model_dump() for c in config.contracts],
            "hardware_revision": config.hardware_revision,
            "files": files,
            "parent": index["markers"][-1]["id"] if index["markers"] else None,
            "index_digest": digest(version_file.read_bytes()) if version_file.is_file() else None,
        }

    def save_stable(self, project_id, data, key, confirmation):
        request_digest = digest(encode(data.model_dump()).encode())
        with self.store.db.transaction(False) as connection:
            previous = connection.execute("SELECT response FROM idempotency WHERE key=?", (key,)).fetchone()
            if previous:
                response = json.loads(previous[0])
                require(
                    response.get("request_digest") == request_digest
                    and response.get("project_id") == project_id,
                    "idempotency_conflict",
                    "Esta clave pertenece a otra operación.",
                    409,
                )
                return response
        plan = self.stable_plan(project_id, data)

        def save(connection):
            # Recheck the composition inside the serialized write, including the index digest.
            require(
                self.stable_plan(project_id, data) == plan,
                "stable_changed",
                "La composición cambió; revisa de nuevo.",
                409,
            )
            root = Path(plan["root"])
            marker_id = str(uuid.uuid5(uuid.NAMESPACE_URL, project_id + ":" + key))
            marker = {
                "format": "projectbench.stable",
                "schema": 1,
                **plan,
                "id": marker_id,
                "created_at": now(),
            }
            marker.pop("root")
            path = inside(root, f".project/stable/{marker_id}.json")
            require(not path.exists(), "stable_exists", "Este marcador ya existe.", 409)
            atomic_json(path, marker)
            summary = {
                k: marker[k]
                for k in (
                    "id",
                    "created_at",
                    "label",
                    "reason",
                    "parent",
                    "repositories",
                    "hardware_revision",
                )
            }
            summary["path"] = f".project/stable/{marker_id}.json"
            summary["sha256"] = digest(path.read_bytes())
            index, _ = self.version_index(root)
            index.update(project_id=plan["portable_id"])
            index["markers"].append(summary)
            atomic_json(inside(root, ".version"), index)
            self.store.event(connection, "project.stable.saved", "project", project_id, summary)
            return {**summary, "request_digest": request_digest, "project_id": project_id}

        return self.store._operation(key, "save-stable", plan, save, confirmation, True)

    def marker(self, project_id, marker_id):
        _, root, _ = self.context(project_id)
        require(re.fullmatch(r"[a-f0-9-]{36}", marker_id), "stable_id", "Marcador inválido.")
        index, error = self.version_index(root)
        require(not error, "version_conflict", "No se puede leer .version.", 409)
        summary = next((m for m in index["markers"] if m["id"] == marker_id), None)
        require(summary, "stable_missing", "No se encontró el marcador.", 404)
        path = inside(root, f".project/stable/{marker_id}.json")
        require(
            path.is_file()
            and path.stat().st_size < 32 * 1024 * 1024
            and digest(path.read_bytes()) == summary["sha256"],
            "stable_integrity",
            "La instantánea cambió o no está disponible.",
            409,
        )
        marker = json.loads(path.read_text(encoding="utf-8"))
        files = []
        for name, info in marker["files"].items():
            target = inside(root, name)
            if name == ".project/projectbench.json":
                with self.store.db.transaction(False) as connection:
                    project = self.store._project(connection, project_id)
                    current = digest(
                        encode(ProjectFiles(self.store).manifest(connection, project, {})).encode()
                    )
            else:
                current = digest(target.read_bytes()) if target.is_file() else None
            files.append(
                {
                    "path": name,
                    "sha256": info["sha256"],
                    "current_digest": current,
                    "changed": current != info["sha256"],
                    "restorable": True,
                }
            )
        return {"marker": {k: v for k, v in marker.items() if k != "files"}, "files": files}

    def restore_plan(self, project_id, data):
        project, root, config = self.context(project_id)
        require(
            project["revision"] == data.expected_revision,
            "revision_conflict",
            "La ficha cambió; recarga.",
            409,
        )
        comparison = self.marker(project_id, data.marker_id)
        allowed = {f["path"]: f for f in comparison["files"] if f["restorable"]}
        require(
            all(p in allowed for p in data.paths) and len(set(data.paths)) == len(data.paths),
            "restore_scope",
            "Solo puedes recuperar archivos comunes de este marcador.",
        )
        for name in data.paths:
            require(
                name == ".project/projectbench.json"
                or (
                    PurePosixPath(name).parts[0]
                    in {
                        ".docs",
                        ".hardware",
                        ".tools",
                        ".data",
                        *(PurePosixPath(s.path).parts[0] for s in config.sections),
                    }
                    and name != ".hardware/materials.json"
                ),
                "restore_scope",
                "La lista de materiales se revisa desde Hardware.",
            )
        metadata = None
        if ".project/projectbench.json" in data.paths:
            marker = json.loads(
                inside(root, f".project/stable/{data.marker_id}.json").read_text(encoding="utf-8")
            )
            info = marker["files"][".project/projectbench.json"]
            raw = base64.b64decode(info["content"], validate=True)
            require(
                digest(raw) == info["sha256"],
                "stable_integrity",
                "La ficha de la instantánea no es válida.",
                409,
            )
            from .models import ProjectManifest

            manifest = ProjectManifest.model_validate_json(raw).model_dump(by_alias=True)
            require(
                manifest["id"] == project["metadata"].get("portable_id", project_id),
                "stable_identity",
                "La instantánea pertenece a otro proyecto.",
                409,
            )
            if manifest.get("workspace"):
                self.validate(project, root, WorkspaceConfig.model_validate(manifest["workspace"]))
            target = inside(root, ".project/projectbench.json")
            require(
                not project["metadata_sync"].get("pending")
                and project["metadata_sync"].get("digest") == digest(target.read_bytes()),
                "metadata_changed",
                "Revisa y sincroniza los metadatos antes de recuperar la ficha.",
                409,
            )
            metadata = {
                k: manifest[k]
                for k in (
                    "name",
                    "kind",
                    "status",
                    "description",
                    "workspace",
                    "classification",
                    "content_types",
                    "automation",
                )
            }
        return {
            "project_id": project_id,
            "root": str(root),
            "marker_id": data.marker_id,
            "revision": project["revision"],
            "files": [allowed[p] for p in data.paths],
            "metadata": metadata,
            "preserved": [
                "identidad",
                "rutas locales",
                "versiones A.B.C protegidas",
                "partes",
                "inventario y movimientos",
            ],
        }

    def restore(self, project_id, data, confirmation):
        plan = self.restore_plan(project_id, data)
        self.store.confirmations.verify(confirmation, "stable-restore", plan)
        root = Path(plan["root"])
        marker = json.loads(
            inside(root, f".project/stable/{data.marker_id}.json").read_text(encoding="utf-8")
        )
        recovery_id = str(uuid.uuid4())
        recovery = inside(root, f".project/recovery/{recovery_id}.json")
        with self.store.write() as connection:
            require(
                self.restore_plan(project_id, data) == plan,
                "restore_changed",
                "Los archivos cambiaron; revisa de nuevo.",
                409,
            )
            originals = {}
            for file in plan["files"]:
                path = inside(root, file["path"])
                originals[file["path"]] = (
                    base64.b64encode(path.read_bytes()).decode() if path.is_file() else None
                )
            atomic_json(
                recovery,
                {
                    "format": "projectbench.recovery",
                    "created_at": now(),
                    "files": originals,
                },
            )
            from .file_io import replace_file

            for file in plan["files"]:
                if file["path"] == ".project/projectbench.json":
                    continue  # Mirror is exported by the durable metadata queue after the transaction.
                path = inside(root, file["path"])
                info = marker["files"][file["path"]]
                raw = base64.b64decode(info["content"], validate=True)
                require(
                    digest(raw) == info["sha256"],
                    "stable_integrity",
                    "Contenido de instantánea inválido.",
                    409,
                )
                path.parent.mkdir(parents=True, exist_ok=True)
                temp = path.with_name(".projectbench-" + uuid.uuid4().hex + ".tmp")
                try:
                    temp.write_bytes(raw)
                    replace_file(temp, path)
                finally:
                    temp.unlink(missing_ok=True)
            if plan["metadata"]:
                project = self.store._project(connection, project_id)
                values = dict(plan["metadata"])
                metadata = {
                    **project["metadata"],
                    **{
                        k: values.pop(k)
                        for k in ("workspace", "classification", "content_types", "automation")
                    },
                }
                metadata["automation"] = preserve_environment_secrets(
                    metadata["automation"], project["metadata"].get("automation", {})
                )
                local_repositories = {
                    r["id"]: r for r in project["metadata"].get("workspace", {}).get("repositories", [])
                }
                for repository in (metadata.get("workspace") or {}).get("repositories", []):
                    repository["automation"] = preserve_environment_secrets(
                        repository["automation"],
                        local_repositories.get(repository["id"], {}).get("automation", {}),
                    )
                self.store._update(
                    connection,
                    "projects",
                    project_id,
                    ProjectUpdate(expected_revision=project["revision"], metadata=metadata, **values),
                )
            self.store.event(
                connection,
                "project.stable.restored",
                "project",
                project_id,
                {"marker_id": data.marker_id, "recovery_id": recovery_id, "paths": data.paths},
            )
        return {"restored": data.paths, "recovery": str(recovery.relative_to(root))}

    def observe_run(self, record):
        project, root, config = self.context(record["project_id"])
        repository = next((r for r in config.repositories if r.id == record.get("repository_id")), None)
        value = {
            "run_id": record["id"],
            "action": record["action"],
            "status": record["status"],
            "repository_id": record.get("repository_id"),
            "observation": self.observation(root, repository, [s.path for s in config.sections])
            if repository
            else None,
        }
        with self.store.write() as connection:
            self.store.event(connection, "project.repository.observed", "project", project["id"], value)
        return {"recorded": True}
