from __future__ import annotations

import codecs
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path

from pydantic import ValidationError

from .database import encode, now
from .errors import DomainError, require
from .file_io import replace_file
from .models import ProjectUpdate, ToolConfiguration, ToolProfile, ToolRecipe
from .project_process import ProcessTree
from .store import row_json


def read_json(path):
    require(path.stat().st_size <= 2 * 1024 * 1024, "large_configuration", "Configuracion demasiado grande.")
    return json.loads(path.read_text(encoding="utf-8-sig"))


def atomic_json(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(encode(value), encoding="utf-8")
    replace_file(temporary, path)


def resolve_inside(root, relative="."):
    candidate = (root / relative).resolve()
    require(candidate.is_relative_to(root), "outside_project", "La ruta debe estar dentro del proyecto.", 403)
    require(candidate.exists(), "path_missing", "La ruta ya no existe.", 404)
    return candidate


def quiet_flags():
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}


def executable_path(root, value):
    candidate = (root / value).resolve()
    return str(candidate) if candidate.is_file() else shutil.which(value)


class ProjectTools:
    def __init__(self, store):
        self.store = store
        self.directory = store.db.data_dir / "project-runs"
        self.directory.mkdir(exist_ok=True)
        self.lock = threading.RLock()
        self.process_slots = threading.BoundedSemaphore(4)
        self.active = {}
        self.repository_selection = ContextVar("projectbench_repository", default=None)
        for path in self.directory.glob("*.json"):
            try:
                record = read_json(path)
                if record["status"] in {"queued", "running"}:
                    record.update(status="interrupted", finished_at=now())
                    atomic_json(path, record)
            except (OSError, ValueError, KeyError):
                continue

    @contextmanager
    def repository_scope(self, project_id, repository_id=None):
        token = self.repository_selection.set((project_id, repository_id) if repository_id else None)
        try:
            yield self
        finally:
            self.repository_selection.reset(token)

    def root(self, project_id):
        project = self.store.project(project_id)
        root = Path(project["root_path"]).resolve()
        require(root.is_dir(), "missing_root", "La carpeta del proyecto no esta disponible.", 404)
        selection = self.repository_selection.get()
        if selection and selection[0] == project_id:
            repository = next((r for r in project["metadata"].get("workspace", {}).get("repositories", [])
                               if r["id"] == selection[1]), None)
            require(repository, "repository_missing", "No existe el repositorio seleccionado.", 404)
            from .project_structure import inside
            root = inside(root, repository["relative_path"], True)
            require(root.is_dir(), "missing_root", "El repositorio no está disponible.", 404)
            project = {**project, "metadata": {**project["metadata"], "automation": repository.get("automation", {})}}
        return project, root

    def files(self, project_id, relative="."):
        _, root = self.root(project_id)
        folder = resolve_inside(root, relative)
        require(folder.is_dir(), "not_directory", "Selecciona una carpeta.")
        entries = []
        try:
            children = sorted(folder.iterdir(), key=lambda p: (not p.is_dir(), p.name.casefold()))
            for path in children[:500]:
                try:
                    stat = path.stat()
                    entries.append(
                        {
                            "name": path.name,
                            "path": path.relative_to(root).as_posix(),
                            "directory": path.is_dir(),
                            "size": stat.st_size,
                            "modified_at": datetime.fromtimestamp(stat.st_mtime, UTC).isoformat(),
                            "accessible": path.resolve().is_relative_to(root),
                        }
                    )
                except OSError:
                    continue
        except OSError as exc:
            raise DomainError("folder_unreadable", "No se puede leer esta carpeta.", 403) from exc
        current = folder.relative_to(root).as_posix()
        return {
            "path": current,
            "parent": folder.parent.relative_to(root).as_posix() if folder != root else None,
            "entries": entries,
            "truncated": len(children) > 500,
        }

    def activity(self, project_id):
        self.store.project(project_id)
        with self.store.db.transaction(False) as connection:
            owners = [project_id]
            for table in ("parts", "material_needs", "documents"):
                owners.extend(
                    row[0]
                    for row in connection.execute(f"SELECT id FROM {table} WHERE project_id=?", (project_id,))
                )
            owners.extend(
                row[0]
                for row in connection.execute(
                    "SELECT id FROM movements WHERE source_location_id IN (SELECT id FROM locations WHERE project_id=?) OR destination_location_id IN (SELECT id FROM locations WHERE project_id=?)",
                    (project_id, project_id),
                )
            )
            placeholders = ",".join("?" for _ in owners)
            return [
                row_json(row)
                for row in connection.execute(
                    f"SELECT * FROM events WHERE entity_id IN ({placeholders}) OR json_extract(payload,'$.project_id')=? ORDER BY sequence DESC LIMIT 200",
                    [*owners, project_id],
                )
            ]

    def file(self, project_id, relative):
        _, root = self.root(project_id)
        path = resolve_inside(root, relative)
        require(path.is_file(), "not_file", "Selecciona un archivo.")
        return path

    def preview_file(self, project_id, relative):
        path = self.file(project_id, relative)
        raw = path.read_bytes()[:262145] if path.stat().st_size <= 262144 else b""
        try:
            text = raw.decode("utf-8-sig") if raw and b"\x00" not in raw else None
        except UnicodeDecodeError:
            text = None
        return {
            "path": relative,
            "size": path.stat().st_size,
            "text": text,
            "message": "Vista de texto UTF-8 hasta 256 KiB. Descarga el archivo para abrir otros formatos.",
        }

    def git_command(self, root, *args):
        git = shutil.which("git")
        require(git, "git_missing", "Git no esta instalado o no figura en PATH.", 409)
        try:
            return subprocess.run(
                [
                    git,
                    "--no-pager",
                    "--no-optional-locks",
                    "-c",
                    "core.fsmonitor=false",
                    "-C",
                    str(root),
                    *args,
                ],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=12,
                encoding="utf-8",
                errors="replace",
                check=False,
                env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0"},
                **quiet_flags(),
            )
        except subprocess.TimeoutExpired as exc:
            raise DomainError(
                "git_timeout", "Git ha tardado demasiado. Intenta actualizar de nuevo.", 409
            ) from exc

    def git(self, project_id):
        self.require_repository_selection(project_id)
        _, root = self.root(project_id)
        if not shutil.which("git"):
            return {
                "available": False,
                "repository": False,
                "message": "Instala Git para consultar el historial.",
            }
        top = self.git_command(root, "rev-parse", "--show-toplevel")
        if top.returncode or (self.repository_selection.get() and Path(top.stdout.strip()).resolve() != root):
            return {
                "available": True,
                "repository": False,
                "message": "Esta carpeta no tiene un repositorio Git propio.",
            }
        branch = self.git_command(root, "symbolic-ref", "--quiet", "--short", "HEAD").stdout.strip()
        history = self.git_command(root, "log", "-60", "--format=%H%x00%h%x00%aN%x00%aI%x00%s%x00", "--", ".")
        fields = history.stdout.split("\x00")
        commits = []
        for index in range(0, len(fields) - 5, 5):
            full, short, author, timestamp, subject = fields[index : index + 5]
            if re.fullmatch(r"[a-f0-9]{40,64}", full.strip()):
                commits.append(
                    {
                        "id": full.strip(),
                        "short": short,
                        "author": author,
                        "date": timestamp,
                        "subject": subject,
                    }
                )
        status = self.git_command(
            root, "status", "--porcelain=v1", "-z", "--untracked-files=normal", "--", "."
        )
        records, changes, index = status.stdout.split("\x00"), [], 0
        while index < len(records):
            row = records[index]
            index += 1
            if len(row) < 3:
                continue
            change = {"status": row[:2], "path": row[3:]}
            if "R" in row[:2] or "C" in row[:2]:
                change["previous_path"] = records[index] if index < len(records) else ""
                index += 1
            changes.append(change)
        diff = self.git_command(root, "diff", "--no-ext-diff", "--no-textconv", "--stat", "--", ".")
        staged = self.git_command(
            root, "diff", "--cached", "--no-ext-diff", "--no-textconv", "--stat", "--", "."
        )
        return {
            "available": True,
            "repository": True,
            "root": top.stdout.strip(),
            "branch": branch or "HEAD separado",
            "commits": commits,
            "changes": changes[:500],
            "changes_total": len(changes),
            "diff": diff.stdout[:50000],
            "staged_diff": staged.stdout[:50000],
            "branches": self.git_command(root, "for-each-ref", "--format=%(refname:short)", "refs/heads").stdout.splitlines()[:200],
            "tags": self.git_command(root, "tag", "--sort=-version:refname").stdout.splitlines()[:200],
        }

    def require_repository_selection(self, project_id):
        project = self.store.project(project_id)
        repositories = project["metadata"].get("workspace", {}).get("repositories", [])
        if repositories:
            require(self.repository_selection.get() is not None and self.repository_selection.get()[0] == project_id, "repository_required",
                    "Selecciona el repositorio de destino para Git y herramientas.", 409)

    def catalog(self, project_id):
        self.require_repository_selection(project_id)
        project, root = self.root(project_id)
        python = next(
            (
                str(p)
                for p in (
                    root / ".venv/Scripts/python.exe",
                    root / ".venv/bin/python",
                    root / ".venv311/Scripts/python.exe",
                )
                if p.is_file()
            ),
            shutil.which("python") or sys.executable,
        )
        recipes, warnings = {}, []

        def add(name, title, command, category="Proyecto", **extra):
            recipes[name] = {
                "name": name,
                "label": title,
                "command": command,
                "category": category,
                "cwd": ".",
                "environment": {},
                "timeout": 300,
                "source": "Detectada",
                **extra,
            }

        if (root / "main.py").is_file():
            add("start", "Iniciar", ["{python}", "{root}/main.py"])
        if (root / "package.json").is_file():
            add("start", "Iniciar", ["npm", "start"])
            add("npm-build", "Compilar con npm", ["npm", "run", "build"], "Compilar")
            add("npm-test", "Pruebas npm", ["npm", "test"], "Pruebas")
        if (
            (root / "pyproject.toml").is_file()
            or (root / "requirements.txt").is_file()
            or (root / "main.py").is_file()
        ):
            add("test", "Ejecutar pruebas", ["{python}", "-m", "pytest"], "Pruebas")
            add("lint", "Analizar con Ruff", ["{python}", "-m", "ruff", "check", "."], "Pruebas")
            add(
                "coverage",
                "Medir cobertura",
                ["{python}", "-m", "coverage", "run", "-m", "pytest"],
                "Pruebas",
            )
            add(
                "environment-create",
                "Crear entorno Python",
                ["{python}", "-m", "venv", "{root}/.venv"],
                "Entorno",
            )
            target = ["-e", "."] if (root / "pyproject.toml").is_file() else ["-r", "requirements.txt"]
            if (root / "pyproject.toml").is_file() or (root / "requirements.txt").is_file():
                add(
                    "environment-install",
                    "Instalar dependencias",
                    ["{python}", "-m", "pip", "install", *target],
                    "Entorno",
                )
        for pattern, executable, build, test in (
            ("*.csproj", "dotnet", ["build"], ["test"]),
            ("Cargo.toml", "cargo", ["build"], ["test"]),
            ("go.mod", "go", None, ["test", "./..."]),
            ("CMakeLists.txt", "cmake", ["--build", "build"], None),
        ):
            if next(root.glob(pattern), None):
                if build:
                    add(executable + "-build", "Compilar · " + executable, [executable, *build], "Compilar")
                if test:
                    add(executable + "-test", "Pruebas · " + executable, [executable, *test], "Pruebas")
        for name, title, command in (
            ("git-init", "Inicializar Git", ["git", "init"]),
            ("git-switch", "Cambiar de rama", ["git", "switch"]),
            ("git-branch-create", "Crear y cambiar de rama", ["git", "switch", "-c"]),
            ("git-tag", "Crear etiqueta", ["git", "tag"]),
            ("git-stage", "Preparar cambios del proyecto", ["git", "add", "--", "."]),
            ("git-commit", "Crear commit de cambios preparados", ["git", "commit", "-m"]),
            ("git-status", "Estado de Git", ["git", "status", "--short"]),
            ("git-fetch", "Git fetch", ["git", "fetch"]),
            ("git-pull", "Git pull · avance rapido", ["git", "pull", "--ff-only"]),
            ("git-push", "Git push", ["git", "push"]),
            ("gource", "Visualizar con Gource", ["gource", "{root}"]),
            ("github-actions", "Ejecuciones de GitHub Actions", ["gh", "run", "list"]),
            ("git-save", "Guardar con ToHub", ["ToHub", "--repo", "{root}", "set"]),
            ("docker-info", "Informacion de Docker", ["docker", "info"]),
            ("adr", "Decisiones de arquitectura", ["adr", "list"]),
        ):
            add(
                name,
                title,
                command,
                "Git"
                if name.startswith("git") or name in {"gource", "github-actions"}
                else "Otras herramientas",
            )
        profiles = {"default": {"environment": {}, "args": {}}}
        manifest, fingerprints = {}, {}
        config_root = root / ".project"
        for directory in (config_root / "recipes", config_root / "profiles"):
            if not directory.is_dir() or not directory.resolve().is_relative_to(root):
                continue
            for path in sorted(directory.glob("*.json"))[:100]:
                try:
                    resolve_inside(root, str(path.relative_to(root)))
                    value = read_json(path)
                    require(isinstance(value, dict), "invalid_configuration", "Se esperaba un objeto JSON.")
                    fingerprints[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
                    if directory.name == "profiles":
                        profiles[path.stem] = ToolProfile.model_validate(
                            {k: value.get(k, {}) for k in ("environment", "args")}
                        ).model_dump()
                    else:
                        name = value.get("name", path.stem)
                        require(
                            re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", name),
                            "recipe_name",
                            "Nombre de receta invalido.",
                        )
                        recipe = {
                            "name": name,
                            "label": {
                                "start": "Iniciar",
                                "build": "Compilar",
                                "test": "Ejecutar pruebas",
                            }.get(name, name.replace("-", " ").capitalize()),
                            "category": "ProjectDock",
                            "cwd": value.get("cwd", "."),
                            "environment": value.get("environment", {}),
                            "timeout": value.get("timeout") or 3600,
                            "mode": value.get("mode", "sequence"),
                            "source": "ProjectDock",
                        }
                        recipe["steps" if value.get("steps") else "command"] = value.get("steps") or [
                            *value.get("command", []),
                            *value.get("args", []),
                        ]
                        ToolRecipe.model_validate({k: v for k, v in recipe.items() if k != "source"})
                        if (
                            value.get("lua")
                            or value.get("options")
                            or value.get("io") == "inherit"
                            or value.get("interactive")
                        ):
                            recipe["unavailable"] = (
                                "Esta receta necesita opciones tipadas, Lua o una terminal. Crea una adaptacion web explicita."
                            )
                        recipes[name] = recipe
                except (OSError, ValueError, DomainError, TypeError) as exc:
                    warnings.append(f"{path.name}: {str(exc)[:180]}")
        manifest_path = config_root / "project.json"
        if manifest_path.is_file() and manifest_path.resolve().is_relative_to(root):
            try:
                manifest = read_json(manifest_path)
                require(isinstance(manifest, dict), "invalid_configuration", "Se esperaba un objeto JSON.")
                fingerprints[".project/project.json"] = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
            except (OSError, ValueError, DomainError):
                manifest = {}
                warnings.append("No se pudo leer el manifiesto de ProjectDock.")
        custom = project["metadata"].get("automation", {"recipes": [], "profiles": {}})
        if root == Path(project["root_path"]).resolve() and project["metadata"].get("workspace", {}).get("repositories"):
            recipes["git-stage"]["command"] = ["git", "add", "--", ".", *[
                ":(exclude)" + name for name in sorted({".project", ".docs", ".hardware", ".tools", ".data", ".version",
                    *(s["path"].replace("\\", "/").split("/")[0] for s in project["metadata"]["workspace"].get("sections", []))})]]
        try:
            config = ToolConfiguration(expected_revision=project["revision"], **custom)
        except (ValidationError, TypeError):
            config = ToolConfiguration(expected_revision=project["revision"])
            warnings.append("La configuracion personalizada necesita revision.")
        for recipe in config.recipes:
            recipes[recipe.name] = {**recipe.model_dump(), "source": "Personalizada"}
        profiles.update({key: value.model_dump() for key, value in config.profiles.items()})
        tools = manifest.get("tools", {})
        if not isinstance(tools, dict):
            tools = {}
        substitutions = {"root": str(root), "python": python}
        for key, value in tools.items():
            if isinstance(value, dict):
                substitutions["tool:" + key] = (
                    str(value.get("executable") or key)
                    .replace("{python}", python)
                    .replace("{root}", str(root))
                )
        return project, root, recipes, profiles, substitutions, fingerprints, warnings, config

    def overview(self, project_id):
        project, root, recipes, profiles, substitutions, _, warnings, config = self.catalog(project_id)
        result = []
        selection = self.repository_selection.get()
        git_root = self.git_command(root, "rev-parse", "--show-toplevel") if selection and shutil.which("git") else None
        own_git = not selection or bool(git_root and git_root.returncode == 0 and Path(git_root.stdout.strip()).resolve() == root)
        for name, recipe in recipes.items():
            reason = recipe.get("unavailable", "")
            if name.startswith("git-") and name != "git-init" and not own_git:
                reason = "Inicializa un repositorio Git propio para este componente."
            command = recipe.get("command", [])
            try:
                executable = self.expand(command[0], substitutions) if command else None
                if executable and not executable_path(root, executable):
                    reason = (
                        f"No se encuentra {Path(executable).name}. Instala la herramienta o revisa su ruta."
                    )
            except DomainError as exc:
                reason = exc.message
            result.append(
                {
                    "name": name,
                    "label": recipe["label"],
                    "category": recipe["category"],
                    "source": recipe["source"],
                    "available": not bool(reason),
                    "reason": reason,
                }
            )
        return {
            "actions": result,
            "profiles": list(profiles),
            "python": substitutions["python"],
            "warnings": warnings,
            "configuration": config.model_dump(),
            "root": str(root),
            "revision": project["revision"],
            "runs": [r for r in self.runs(project_id) if not selection or r.get("repository_id") == selection[1]],
        }

    @staticmethod
    def expand(value, substitutions):
        for key, replacement in substitutions.items():
            value = value.replace("{" + key + "}", replacement)
        require(
            not re.search(r"\{(?:root|python|tool:)[^}]*\}", value),
            "unknown_tool",
            "La receta referencia una herramienta sin configurar.",
        )
        require("\x00" not in value, "invalid_argument", "Un argumento contiene un caracter no admitido.")
        return value

    def configure(self, project_id, data):
        self.require_repository_selection(project_id)
        project, _ = self.root(project_id)
        names = [recipe.name for recipe in data.recipes]
        require(
            len(names) == len(set(names)), "duplicate_recipe", "Los nombres de las recetas deben ser unicos."
        )
        selection = self.repository_selection.get()
        if selection and selection[0] == project_id:
            metadata = self.store.project(project_id)["metadata"]
            for repository in metadata["workspace"]["repositories"]:
                if repository["id"] == selection[1]:
                    repository["automation"] = data.model_dump(exclude={"expected_revision"})
        else:
            metadata = {**project["metadata"], "automation": data.model_dump(exclude={"expected_revision"})}
        return self.store.update(
            "projects", project_id, ProjectUpdate(expected_revision=data.expected_revision, metadata=metadata)
        )

    def plan(self, project_id, request):
        project, root, recipes, profiles, substitutions, fingerprints, _, _ = self.catalog(project_id)
        if self.repository_selection.get() and request.action.startswith("git-") and request.action != "git-init":
            top = self.git_command(root, "rev-parse", "--show-toplevel")
            require(top.returncode == 0 and Path(top.stdout.strip()).resolve() == root,
                    "repository_root", "Inicializa un Git propio antes de operar sobre este componente.", 409)
            if request.action == "git-commit" and root == Path(project["root_path"]).resolve():
                global_roots = {".project", ".docs", ".hardware", ".tools", ".data", ".version",
                    *(s["path"].replace("\\", "/").split("/")[0] for s in project["metadata"].get("workspace", {}).get("sections", []))}
                staged = self.git_command(root, "diff", "--cached", "--name-only", "-z")
                require(not any(name.split("/")[0] in global_roots for name in staged.stdout.split("\0") if name),
                        "global_files_staged", "Hay archivos globales preparados en este repositorio heredado. Revísalos antes de crear el commit; su control corresponde a Save Stable.", 409)
        require(request.profile in profiles, "profile_missing", "No existe el perfil seleccionado.")
        profile = profiles[request.profile]
        environments = []
        nodes = [0]

        def build(name, ancestors=()):
            nodes[0] += 1
            require(
                nodes[0] <= 64 and len(ancestors) < 12 and name not in ancestors,
                "recipe_cycle",
                "Grupo de recetas ciclico o demasiado grande.",
            )
            require(name in recipes, "recipe_missing", "No existe la receta seleccionada.", 404)
            recipe = recipes[name]
            require(not recipe.get("unavailable"), "unsupported_recipe", recipe.get("unavailable", ""), 409)
            if recipe.get("steps"):
                return {
                    "mode": recipe.get("mode", "sequence"),
                    "steps": [build(child, (*ancestors, name)) for child in recipe["steps"]],
                }
            command = [self.expand(str(x), substitutions) for x in recipe.get("command", [])]
            require(command, "empty_command", "La receta no tiene comando.")
            if name in profile.get("args", {}):
                command.extend(self.expand(x, substitutions) for x in profile["args"][name])
            command.extend(request.arguments)
            require(
                sum(len(argument) + 3 for argument in command) < 30000,
                "command_too_large",
                "El comando supera el tamano permitido.",
            )
            executable = executable_path(root, command[0])
            require(executable, "executable_missing", "No se encuentra el ejecutable de esta receta.", 409)
            command[0] = executable
            if os.name == "nt" and Path(executable).suffix.lower() in {".cmd", ".bat"}:
                require(
                    not any(re.search(r'[&|<>^()%!\r\n"]', arg) for arg in command),
                    "unsafe_batch",
                    "Los argumentos de CMD/BAT contienen metacaracteres. Usa un ejecutable o script directo.",
                )
            cwd = resolve_inside(root, self.expand(recipe.get("cwd", "."), substitutions))
            require(cwd.is_dir(), "invalid_cwd", "La carpeta de ejecucion no existe.")
            environment = {
                **{k: str(v) for k, v in recipe.get("environment", {}).items()},
                **profile.get("environment", {}),
            }
            require(
                all(k and "=" not in k and "\x00" not in k + v for k, v in environment.items()),
                "invalid_environment",
                "Variables de entorno invalidas.",
            )
            environments.append(environment)
            return {
                "name": name,
                "command": command,
                "cwd": str(cwd),
                "timeout": recipe.get("timeout", 300),
                "environment_index": len(environments) - 1,
            }

        node = build(request.action)
        secret_values = [
            value
            for environment in [os.environ, *environments]
            for key, value in environment.items()
            if re.search(r"secret|token|password|api.?key", key, re.IGNORECASE) and len(value) >= 4
        ]

        def public(node):
            if "steps" in node:
                return {"mode": node["mode"], "steps": [public(child) for child in node["steps"]]}
            return {k: v for k, v in node.items() if k != "environment_index"}

        public_plan = public(node)
        require(
            len(encode(public_plan)) < 1024 * 1024, "plan_too_large", "El plan contiene demasiados datos."
        )
        require(
            not any(secret in encode(public_plan) for secret in secret_values),
            "secret_in_command",
            "Referencia los secretos mediante variables de entorno, no en argumentos.",
        )
        if request.action.startswith("git-"):
            fingerprints["git-state"] = hashlib.sha256(encode({
                "head": self.git_command(root, "rev-parse", "HEAD").stdout,
                "branch": self.git_command(root, "symbolic-ref", "--quiet", "HEAD").stdout,
                "status": self.git_command(root, "status", "--porcelain=v1").stdout,
                "refs": self.git_command(root, "for-each-ref", "--format=%(objectname) %(refname)").stdout,
                "diff": self.git_command(root, "diff", "--no-ext-diff", "--no-textconv", "--binary").stdout,
                "staged": self.git_command(root, "diff", "--cached", "--no-ext-diff", "--no-textconv", "--binary").stdout,
            }).encode()).hexdigest()
        payload = {
            "project_id": project_id,
            "repository_id": self.repository_selection.get()[1] if self.repository_selection.get() else None,
            "revision": project["revision"],
            "request": request.model_dump(),
            "plan": public_plan,
            "configuration_digest": hashlib.sha256(
                encode({"files": fingerprints, "environments": environments}).encode()
            ).hexdigest(),
        }
        return payload, node, environments, secret_values

    def preview(self, project_id, request):
        payload, _, _, _ = self.plan(project_id, request)
        return {
            "plan": payload["plan"],
            "confirmation_token": self.store.confirmations.issue("project-run", payload),
            "expires_in": 300,
        }

    def start(self, project_id, request, key, confirmation):
        payload, node, environments, secrets = self.plan(project_id, request)
        with self.lock:

            def create(connection):
                require(
                    not any(job["project_id"] == project_id for job in self.active.values()),
                    "project_busy",
                    "Ya hay una tarea activa en este proyecto.",
                    409,
                )
                record = {
                    "id": str(uuid.uuid4()),
                    "project_id": project_id,
                    "repository_id": payload["repository_id"],
                    "action": request.action,
                    "profile": request.profile,
                    "status": "queued",
                    "started_at": now(),
                    "finished_at": None,
                    "exit_code": None,
                    "plan": payload["plan"],
                }
                atomic_json(self.directory / (record["id"] + ".json"), record)
                self.store.event(
                    connection,
                    "project.run.started",
                    "project",
                    project_id,
                    {"run_id": record["id"], "action": request.action},
                )
                return record

            record = self.store._operation(key, "project-run", payload, create, confirmation, True)
            if record["status"] == "queued" and record["id"] not in self.active:
                persisted = self.get_run(project_id, record["id"])
                if persisted["status"] != "queued":
                    return persisted
                cancel = threading.Event()
                worker = threading.Thread(
                    target=self._worker, args=(record, node, environments, secrets, cancel), daemon=True
                )
                self.active[record["id"]] = {"project_id": project_id, "cancel": cancel, "thread": worker}
                worker.start()
            return record

    def _worker(self, record, node, environments, secrets, cancel):
        path = self.directory / (record["id"] + ".json")
        log_path = self.directory / (record["id"] + ".log")
        output_lock, written = threading.Lock(), [0]
        timed_out = threading.Event()

        def output(text):
            for secret in secrets:
                text = text.replace(secret, "[OCULTO]")
            with output_lock:
                if written[0] < 2 * 1024 * 1024:
                    with log_path.open("a", encoding="utf-8") as stream:
                        stream.write(text)
                    written[0] += len(text.encode("utf-8"))

        def execute(node):
            if cancel.is_set():
                return 130
            if "steps" in node:
                if node["mode"] == "parallel":
                    with ThreadPoolExecutor(max_workers=4) as executor:
                        codes = list(executor.map(execute, node["steps"]))
                    return next((code for code in codes if code), 0)
                for child in node["steps"]:
                    code = execute(child)
                    if code:
                        return code
                return 0
            output("\n▶ " + node["name"] + "\n")
            environment = {
                **os.environ,
                **environments[node["environment_index"]],
                "PYTHONUNBUFFERED": "1",
                "PYTHONIOENCODING": "utf-8",
                "GIT_TERMINAL_PROMPT": "0",
            }
            while not self.process_slots.acquire(timeout=0.1):
                if cancel.is_set():
                    return 130
            try:
                process = subprocess.Popen(
                    node["command"],
                    cwd=node["cwd"],
                    env=environment,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    **(quiet_flags() if os.name == "nt" else {"start_new_session": True}),
                )
                tree = ProcessTree(process)

                def pump():
                    decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
                    buffer = ""
                    carry = max((len(secret) for secret in secrets), default=1) - 1
                    while True:
                        chunk = process.stdout.read1(4096)
                        if not chunk:
                            break
                        buffer += decoder.decode(chunk)
                        split = (
                            buffer.rfind("\n") + 1
                            if not any("\n" in secret for secret in secrets)
                            else max(0, len(buffer) - carry)
                        )
                        if not split:
                            split = max(0, len(buffer) - carry)
                        for secret in secrets:
                            offset = buffer.find(secret)
                            while offset >= 0:
                                if offset < split < offset + len(secret):
                                    split = offset
                                offset = buffer.find(secret, offset + 1)
                        if split:
                            output(buffer[:split])
                            buffer = buffer[split:]
                    output(buffer + decoder.decode(b"", final=True))

                reader = threading.Thread(target=pump, daemon=True)
                reader.start()
                deadline = time.monotonic() + node["timeout"]
                try:
                    while process.poll() is None:
                        if cancel.wait(0.1) or time.monotonic() > deadline:
                            if not cancel.is_set():
                                timed_out.set()
                            tree.close()
                            process.wait(timeout=5)
                            break
                    return process.returncode
                finally:
                    tree.close()
                    reader.join(timeout=3)
                    process.stdout.close()
            finally:
                self.process_slots.release()

        try:
            record["status"] = "running"
            atomic_json(path, record)
            code = execute(node)
            record.update(
                exit_code=code,
                status="cancelled"
                if cancel.is_set()
                else "timeout"
                if timed_out.is_set()
                else "succeeded"
                if code == 0
                else "failed",
            )
        except Exception as exc:  # noqa: BLE001 -- frontera del worker: guardar el resultado del fallo
            output("\nError: " + str(exc) + "\n")
            record["status"] = "failed"
        finally:
            record["finished_at"] = now()
            if record["action"].startswith("git-"):
                try:
                    from .project_structure import ProjectStructure
                    record["project_tracking"] = ProjectStructure(self.store, self).observe_run(record)
                except Exception as exc:  # noqa: BLE001 -- never repeat a completed remote operation
                    record["project_tracking"] = {"recorded": False, "pending": True, "error": str(exc)}
            atomic_json(path, record)
            try:
                with self.store.write() as connection:
                    self.store.event(
                        connection,
                        "project.run.finished",
                        "project",
                        record["project_id"],
                        {"run_id": record["id"], "status": record["status"]},
                    )
            finally:
                with self.lock:
                    self.active.pop(record["id"], None)

    def runs(self, project_id):
        result = []
        with self.lock:
            for path in self.directory.glob("*.json"):
                try:
                    value = read_json(path)
                    if value["project_id"] == project_id:
                        result.append(value)
                except (OSError, ValueError, KeyError):
                    continue
        return sorted(result, key=lambda row: row["started_at"], reverse=True)[:50]

    def get_run(self, project_id, key):
        require(re.fullmatch(r"[a-f0-9-]{36}", key), "not_found", "Ejecucion no encontrada.", 404)
        path = self.directory / (key + ".json")
        require(path.is_file(), "not_found", "Ejecucion no encontrada.", 404)
        value = read_json(path)
        require(value["project_id"] == project_id, "not_found", "Ejecucion no encontrada.", 404)
        log = path.with_suffix(".log")
        value["output"] = log.read_text(encoding="utf-8", errors="replace")[-100000:] if log.is_file() else ""
        return value

    def stop(self, project_id, key):
        self.get_run(project_id, key)
        with self.lock:
            job = self.active.get(key)
            require(job is not None, "run_finished", "Esta ejecucion ya ha terminado.", 409)
            job["cancel"].set()
        return {"stopping": True, "id": key}

    def close(self):
        with self.lock:
            jobs = list(self.active.values())
            for job in jobs:
                job["cancel"].set()
        for job in jobs:
            job["thread"].join(timeout=8)
