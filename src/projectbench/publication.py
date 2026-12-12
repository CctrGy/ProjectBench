"""Fuentes públicas optativas para Victor.dev; sin publicación remota."""
from __future__ import annotations

import hashlib
import io
import json
import re
import zipfile
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, ValidationError, model_validator

from .errors import DomainError, require


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Locale(Contract):
    summary: str = Field(min_length=1, max_length=500)
    overview: str = Field(min_length=1, max_length=240)
    specs: str = Field(min_length=1, max_length=240)
    installation: str = Field(min_length=1, max_length=240)


class Screenshot(Contract):
    path: str = Field(min_length=1, max_length=240)
    alt: str = Field(min_length=1, max_length=500)


class Assets(Contract):
    icon: str | None = None
    screenshots: list[Screenshot] = Field(default_factory=list, max_length=30)


class Channels(Contract):
    issues: HttpUrl | None = None
    discussions: HttpUrl | None = None


class ReleaseAsset(Contract):
    name: str = Field(min_length=1, max_length=240)
    url: HttpUrl
    platform: str | None = None
    architecture: str | None = None
    hashes_url: HttpUrl | None = None


class Release(Contract):
    tag: str = Field(min_length=1, max_length=100)
    url: HttpUrl
    prerelease: bool
    assets: list[ReleaseAsset] = Field(max_length=100)


class Distribution(Contract):
    releases_url: HttpUrl | None = None
    selected_release: Release | None = None


class Placement(Contract):
    featured: bool = False
    fair: bool = False


class PublicComponent(Contract):
    repository_id: str = Field(min_length=1, max_length=128)
    name: str = Field(min_length=1, max_length=160)
    purpose: str = Field(default="", max_length=1000)
    version: str = Field(default="", max_length=200)
    commit: str | None = Field(default=None, pattern=r"^[a-f0-9]{40,64}$")
    repository_url: HttpUrl | None = None
    downloads: dict[str, HttpUrl] = Field(default_factory=dict, max_length=20)

    @model_validator(mode="after")
    def public_urls(self):
        for value in [self.repository_url, *self.downloads.values()]:
            if value is not None and (value.username or value.password):
                raise ValueError("Los enlaces públicos no pueden contener credenciales.")
        return self


class Publication(Contract):
    format: Literal["victordev.publication"]
    schema_version: Literal[1] = Field(alias="schema")
    project_id: str = Field(min_length=1, max_length=128)
    name: str = Field(min_length=1, max_length=160)
    slug: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")
    repository_url: HttpUrl | None
    website_url: HttpUrl | None
    maturity: Literal["unspecified", "development", "beta", "stable"]
    license: str | None = Field(max_length=120)
    technologies: list[str] = Field(max_length=50)
    platforms: list[str] = Field(max_length=50)
    default_locale: str = Field(pattern=r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")
    locales: dict[str, Locale] = Field(min_length=1, max_length=20)
    assets: Assets
    channels: Channels
    distribution: Distribution
    placement: Placement
    components: list[PublicComponent] = Field(default_factory=list, max_length=100)
    composition_id: str | None = Field(default=None, max_length=128)

    @model_validator(mode="after")
    def locale_keys(self):
        if self.default_locale not in self.locales:
            raise ValueError("El idioma de respaldo debe estar declarado.")
        if any(not re.fullmatch(r"[a-z]{2,3}(-[A-Za-z0-9]{2,8})*", key) for key in self.locales):
            raise ValueError("Código de idioma inválido.")
        return self


class PublicationEdit(Contract):
    publication: Publication
    contents: dict[str, str] = Field(max_length=60)
    fingerprint: str | None = None


def public_path(web, relative):
    require(isinstance(relative, str) and relative and "\\" not in relative
            and not Path(relative).is_absolute() and ":" not in relative
            and all(part not in {"..", "."} for part in relative.split("/")),
            "publication_path", "Ruta pública relativa inválida.")
    target = web / relative
    require(target.resolve().is_relative_to(web.resolve()), "publication_path",
            "El recurso sale de .web/, posiblemente mediante un enlace simbólico.")
    return target


def web_root(root):
    web = root / ".web"
    require(not web.is_symlink() and web.resolve() == root.resolve() / ".web",
            "publication_path", ".web debe ser una carpeta propia del proyecto.")
    return web


def identity(project, root):
    manifest = root / ".project/projectbench.json"
    if manifest.exists():
        try:
            value = json.loads(manifest.read_text(encoding="utf-8-sig"))
            require(isinstance(value.get("id"), str) and value["id"],
                    "publication_identity", "El manifiesto .project no tiene identidad válida.")
            return value["id"]
        except (OSError, ValueError, AttributeError) as exc:
            raise DomainError("publication_identity", "No se puede leer la identidad de .project.") from exc
    return project.get("metadata", {}).get("portable_id", project["id"])


def template(project, root):
    return {"format": "victordev.publication", "schema": 1,
            "project_id": identity(project, root), "name": project["name"],
            "slug": re.sub(r"[^a-z0-9]+", "-", project["name"].lower()).strip("-")[:80] or "proyecto",
            "repository_url": None, "website_url": None, "maturity": "unspecified", "license": None,
            "technologies": [], "platforms": [], "default_locale": "es",
            "locales": {"es": {"summary": project["name"],
                **{key: f"content/es/{key}.md" for key in ("overview", "specs", "installation")}}},
            "assets": {"icon": None, "screenshots": []},
            "channels": {"issues": None, "discussions": None},
            "distribution": {"releases_url": None, "selected_release": None},
            "placement": {"featured": False, "fair": False}}


def references(publication):
    contents = {getattr(locale, key) for locale in publication.locales.values()
                for key in ("overview", "specs", "installation")}
    assets = {s.path for s in publication.assets.screenshots}
    if publication.assets.icon:
        assets.add(publication.assets.icon)
    require(not contents & assets, "publication_path", "Contenido e imagen no pueden compartir archivo.")
    require(all(p.startswith("content/") and p.endswith(".md") for p in contents),
            "publication_path", "Los textos deben estar en content/ y ser Markdown.")
    require(all(p.startswith("assets/") for p in assets), "publication_path", "Las imágenes deben estar en assets/.")
    return contents, assets


def read_file(path):
    require(path.is_file() and path.stat().st_size <= 8 * 1024 * 1024,
            "publication_file", "Falta un recurso público o supera los 8 MiB: " + path.name)
    return path.read_bytes()


def checked(project, root, publication, contents):
    require(publication.project_id == identity(project, root), "publication_identity",
            "project_id no coincide con la identidad portable. Resuelve la discrepancia antes de continuar.")
    web = web_root(root)
    repositories = {r["id"]: r for r in project.get("metadata", {}).get("workspace", {}).get("repositories", [])}
    ids = [component.repository_id for component in publication.components]
    require(len(ids) == len(set(ids)) and set(ids) <= repositories.keys(),
            "publication_components", "Los componentes deben identificar repositorios distintos del proyecto.")
    if publication.composition_id:
        from .project_structure import inside
        version_file = inside(root, ".version")
        require(version_file.is_file() and version_file.stat().st_size <= 10 * 1024 * 1024,
                "publication_composition", "No se encuentra el registro de composiciones.")
        try:
            index = json.loads(version_file.read_text(encoding="utf-8-sig"))
        except ValueError as exc:
            raise DomainError("publication_composition", "El registro .version no es válido.") from exc
        require(index.get("format") == "projectbench.composition", "publication_composition", "Formato .version no admitido.")
        marker = next((m for m in index["markers"] if m["id"] == publication.composition_id), None)
        require(marker, "publication_composition", "La composición pública no está registrada.")
        selected = {r["id"]: r for r in marker["repositories"]}
        require(set(ids) == set(selected), "publication_composition", "Una entrega conjunta debe identificar todos sus componentes.")
        require(all(c.version == selected[c.repository_id]["version"] and c.commit == selected[c.repository_id]["commit"]
                    for c in publication.components), "publication_composition", "Las versiones públicas no coinciden con la composición seleccionada.")
    texts, assets = references(publication)
    require(set(contents) == texts, "publication_content", "Deben aportarse exactamente los textos declarados.")
    for relative in texts | assets:
        path = public_path(web, relative)
        if relative in texts:
            require(contents[relative].strip() and len(contents[relative].encode()) <= 1024 * 1024,
                    "publication_content", "Cada texto debe tener contenido y no superar 1 MiB.")
        else:
            read_file(path)
    return texts, assets


def snapshot(web):
    if not web.exists():
        return None
    digest = hashlib.sha256()
    for path in sorted(web.rglob("*")):
        require(not path.is_symlink() and path.resolve().is_relative_to(web.resolve()),
                "publication_path", "No se admiten enlaces en las fuentes públicas.")
        if path.is_file():
            digest.update(path.relative_to(web).as_posix().encode())
            digest.update(read_file(path))
    return digest.hexdigest()


class Publications:
    def __init__(self, tools):
        self.tools = tools

    def view(self, project_id):
        project, root = self.tools.root(project_id)
        web = web_root(root)
        fingerprint = snapshot(web)
        manifest = public_path(web, "publication.json")
        if not manifest.exists():
            require(fingerprint is None, "publication_exists", ".web ya existe sin publication.json. Revísala antes de crear fuentes.")
            value = template(project, root)
            return {"exists": False, "publication": value, "fingerprint": None,
                    "contents": {p: "# " + {"overview": "Presentación", "specs": "Especificaciones", "installation": "Instalación"}[k] + "\n\nPendiente de redactar.\n"
                                 for k, p in value["locales"]["es"].items() if k != "summary"}}
        try:
            publication = Publication.model_validate_json(read_file(manifest))
            texts, _ = references(publication)
            contents = {p: read_file(public_path(web, p)).decode("utf-8-sig") for p in texts}
            checked(project, root, publication, contents)
        except (ValidationError, ValueError) as exc:
            raise DomainError("publication_invalid", "Contrato .web inválido: " + str(exc)) from exc
        return {"exists": True, "publication": publication.model_dump(mode="json", by_alias=True),
                "contents": contents, "fingerprint": fingerprint}

    def save(self, project_id, edit):
        with self.tools.lock:
            project, root = self.tools.root(project_id)
            web = web_root(root)
            require(snapshot(web) == edit.fingerprint, "publication_conflict",
                    "Las fuentes han cambiado. Vuelve a abrir el editor.", 409)
            texts, _ = checked(project, root, edit.publication, edit.contents)
            for relative in sorted(texts):
                path = public_path(web, relative)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(edit.contents[relative], encoding="utf-8")
            public_path(web, "publication.json").write_text(
                edit.publication.model_dump_json(indent=2, by_alias=True) + "\n", encoding="utf-8")
            readme = public_path(web, "README.md")
            if not readme.exists():
                readme.write_text(PUBLIC_README, encoding="utf-8")
            return self.view(project_id)

    def export(self, project_id):
        with self.tools.lock:
            view = self.view(project_id)
            require(view["exists"], "publication_missing", "Primero guarda las fuentes públicas.")
            _, root = self.tools.root(project_id)
            web = web_root(root)
            publication = Publication.model_validate(view["publication"])
            texts, assets = references(publication)
            files = {".web/publication.json": (json.dumps(view["publication"], ensure_ascii=False, indent=2) + "\n").encode(),
                     ".web/README.md": read_file(public_path(web, "README.md")) if (web / "README.md").is_file() else PUBLIC_README.encode()}
            for relative in sorted(texts | assets):
                files[".web/" + relative] = read_file(public_path(web, relative))
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
                for name, value in sorted(files.items()):
                    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    archive.writestr(info, value)
            return stream.getvalue()


PUBLIC_README = """# Fuentes públicas para Victor.dev

Esta carpeta es optativa y se versiona con Git. No publica automáticamente.
Edita datos públicos en publication.json y textos en content/<idioma>/*.md.
La identidad procede de .project/projectbench.json cuando existe. Conserva el slug y su capitalización.
Las imágenes seleccionadas se copian expresamente a assets/; las capturas requieren texto alternativo.
La licencia null indica que no se ha definido. Una release null no habilita descargas.
El estado local, SQLite, .docs, logs y rutas privadas quedan fuera de la exportación.
El ZIP contiene únicamente el contrato y sus recursos declarados, listo para revisión e importación.
Victor.dev conserva sus plantillas, navegación y decisión editorial. Su importador debe registrar
repositorio y commit de origen, resolver enlaces Markdown, aplicar idioma de respaldo y generar
index.html, specs.html e info.html; download.html solo cuando haya una entrega real seleccionada.
Hasta disponer de ese importador se mantiene la publicación manual. No elimines HTML existente.
"""
