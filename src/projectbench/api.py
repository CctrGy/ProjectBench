from __future__ import annotations

import csv
import io
import ipaddress
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Body, Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from starlette.staticfiles import StaticFiles

from . import __version__
from .account_api import register_accounts
from .accounts import COOKIE, Accounts, actor
from .backup import Backups
from .config import Settings
from .database import SCHEMA_VERSION, encode, now
from .documents import Documents
from .errors import DomainError, require
from .git_graph import graph_image
from .interchange import catalog_from_csv
from .models import (
    CatalogImport,
    ClientHello,
    ConditionCreate,
    DemoVersion,
    DocumentCreate,
    LocationCreate,
    LocationUpdate,
    ManifestAction,
    MaterialLink,
    MovementBatch,
    MovementCreate,
    NeedCreate,
    NeedUpdate,
    NetworkChange,
    PartCreate,
    PartRelation,
    PartUpdate,
    ProjectCreate,
    ProjectDiscovery,
    ProjectUpdate,
    ReverseMovement,
    StableRequest,
    StableRestore,
    StructurePrepare,
    ToolConfiguration,
    ToolRun,
    VariantCreate,
    VariantUpdate,
    Verification,
    VersionChange,
    WorkspaceDocument,
    WorkspaceEdit,
)
from .network import NetworkAccess, private_ipv4
from .project_files import ProjectFiles
from .project_identity import ProjectIdentity
from .project_structure import ProjectStructure
from .project_tools import ProjectTools
from .publication import Publication, PublicationEdit, Publications
from .store import Store

PageSize = Annotated[int, Query(ge=1, le=1000)]
Offset = Annotated[int, Query(ge=0)]
OperationKey = Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=128)]
Confirmation = Annotated[str | None, Header(alias="X-Confirmation-Token")]


def get_store(request: Request) -> Store:
    return request.app.state.store


Service = Annotated[Store, Depends(get_store)]


def get_tools(request: Request) -> ProjectTools:
    return request.app.state.project_tools


Tools = Annotated[ProjectTools, Depends(get_tools)]


def get_identity(tools: Tools) -> ProjectIdentity:
    return ProjectIdentity(tools.store, tools)


Identity = Annotated[ProjectIdentity, Depends(get_identity)]


def is_loopback(request):
    try:
        return bool(request.client) and ipaddress.ip_address(request.client.host).is_loopback
    except ValueError:
        return False


def create_app(settings: Settings | None = None):
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app):
        app.state.store = Store(settings.data_dir)
        app.state.accounts = Accounts(app.state.store)
        app.state.project_tools = ProjectTools(app.state.store)
        app.state.network = NetworkAccess(settings, app.state.store)
        app.state.network.store_tools = app.state.project_tools
        app.state.network.start()
        try:
            yield
        finally:
            app.state.network.close()
            app.state.project_tools.close()
            app.state.store.db.flush_events()

    app = FastAPI(
        title="ProjectBench API",
        version=__version__,
        lifespan=lifespan,
        max_body_size=10 * 1024 * 1024,
        description="Proyectos y partes con versiones protegidas; inventario por variante, ubicación y estado.",
    )
    app.state.settings = settings
    register_accounts(app)
    app.mount("/assets", StaticFiles(directory=Path(__file__).parent / "web"), name="assets")

    @app.middleware("http")
    async def access(request, call_next):
        network = request.app.state.network
        if not network.host_allowed(request.url.hostname):
            return JSONResponse(
                {"error": {"code": "invalid_host", "message": "Nombre del servidor no permitido."}}, 400
            )
        accounts = app.state.accounts
        token = request.cookies.get(COOKIE)
        request.state.local = is_loopback(request)
        request.state.user = accounts.session(token)
        request.state.trusted = "local" if is_loopback(request) and not token else False
        public = (request.url.path in {"/", "/api/v1/auth/session", "/api/v1/auth/login", "/api/v1/auth/redeem", "/api/v1/auth/logout"}
                  or request.url.path.startswith("/assets/"))
        if not is_loopback(request):
            if not network.credentials()[0]:
                return JSONResponse({"error": {"code": "remote_disabled", "message": "El acceso remoto está desactivado."}}, 403)
            if not settings.password and not private_ipv4(request.client.host):
                return JSONResponse({"error": {"code": "lan_only", "message": "Solo se admite acceso desde una red local privada."}}, 403)
            # Keep the existing shared LAN credential during migration. Cookies,
            # including expired/revoked cookies, never fall back to that access.
            if not token and accounts.legacy_enabled() and network.authenticate(request.headers.get("authorization", "")):
                request.state.trusted = "legacy"
        if not public and not (request.state.user or request.state.trusted):
            return JSONResponse({"error": {"code": "authentication_required", "message": "Inicia sesión para continuar."}}, 401,
                                headers={"WWW-Authenticate": 'Basic realm="ProjectBench", charset="UTF-8"'})
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            expected_origin = request.url.scheme + "://" + request.headers.get("host", "")
            if (origin and origin != expected_origin) or request.headers.get(
                "sec-fetch-site"
            ) == "cross-site":
                return JSONResponse(
                    {
                        "error": {
                            "code": "invalid_origin",
                            "message": "El origen de la petición no está permitido.",
                        }
                    },
                    403,
                )
            length = request.headers.get("content-length")
            max_body = (
                50 * 1024 * 1024 if request.url.path == "/api/v1/documents/upload" else 10 * 1024 * 1024
            )
            if length and (not length.isdecimal() or int(length) > max_body):
                return JSONResponse(
                    {"error": {"code": "request_too_large", "message": "Petición demasiado grande."}}, 413
                )
        personal = (
            (request.url.path, request.method) in {
                ("/api/v1/auth/profile", "GET"), ("/api/v1/auth/profile", "PATCH"),
                ("/api/v1/auth/devices", "GET"), ("/api/v1/auth/pair", "POST"),
            }
            or (request.method == "DELETE" and request.url.path.startswith("/api/v1/auth/devices/")
                and request.url.path.count("/") == 5)
        )
        if not public and not personal:
            try:
                accounts.authorize(request)
            except DomainError as exc:
                return JSONResponse({"error": {"code": exc.code, "message": exc.message}}, exc.status)
        context = actor.set(request.state.user["id"] if request.state.user else None)
        try:
            response = await call_next(request)
        finally:
            actor.reset(context)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        # Never echo credential inputs, including passwords failing length checks.
        return JSONResponse({"detail": [{k: e[k] for k in ("loc", "msg", "type")} for e in exc.errors()]}, 422)

    @app.exception_handler(DomainError)
    async def domain_error(request, exc):
        return JSONResponse({"error": {"code": exc.code, "message": exc.message}}, exc.status)

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def home():
        path = Path(__file__).parent / "web/index.html"
        return HTMLResponse(path.read_text(encoding="utf-8"))

    @app.get("/api/v1/health", tags=["Sistema"])
    def health(service: Service):
        with service.db.transaction(False) as connection:
            connection.execute("SELECT 1").fetchone()
        return {
            "ok": True,
            "application_version": __version__,
            "schema_version": SCHEMA_VERSION,
            "time": now(),
        }

    @app.get("/api/v1/network", tags=["Vinculación"])
    def network_status(request: Request):
        can_manage = "settings.manage" in request.app.state.accounts.capabilities(
            request.state.user, request.state.trusted
        )
        return request.app.state.network.status(is_loopback(request) and can_manage)

    @app.get("/api/v1/network/qr.svg", tags=["Vinculación"])
    def network_qr(
        request: Request, target: Literal["stable", "lan", "ipv4"] = "stable", address: str | None = None
    ):
        return Response(
            request.app.state.network.qr(target, address),
            media_type="image/svg+xml",
            headers={"Content-Security-Policy": "default-src 'none'; sandbox"},
        )

    @app.post("/api/v1/network/preview", tags=["Vinculación"])
    def network_preview(request: Request, change: NetworkChange):
        require(
            is_loopback(request),
            "local_only",
            "Configura la vinculación desde este ordenador usando 127.0.0.1.",
            403,
        )
        return request.app.state.network.preview(change)

    @app.put("/api/v1/network", tags=["Vinculación"])
    def network_apply(request: Request, change: NetworkChange, confirmation: Confirmation = None):
        require(
            is_loopback(request),
            "local_only",
            "Configura la vinculación desde este ordenador usando 127.0.0.1.",
            403,
        )
        return request.app.state.network.apply(change, confirmation)

    @app.get("/api/v1/projects", tags=["Proyectos"])
    def projects(
        service: Service, q: str = "", status: str | None = None, limit: PageSize = 100, offset: Offset = 0
    ):
        return service.projects(q, status, limit, offset)

    @app.get("/api/v1/summary", tags=["Sistema"])
    def summary(service: Service):
        return service.summary()

    @app.get("/api/v1/integrity", tags=["Sistema"])
    def integrity(service: Service):
        return service.integrity()

    @app.post("/api/v1/projects", status_code=201, tags=["Proyectos"])
    def create_project(data: ProjectCreate, service: Service):
        return service.create_project(data)

    @app.post("/api/v1/projects/{project_id}/sync-project-files", tags=["Metadatos de proyecto"])
    def sync_project_files(project_id: str, service: Service):
        return ProjectFiles(service).retry(project_id)

    @app.post("/api/v1/projects/discover", tags=["Metadatos de proyecto"])
    def discover_project(data: ProjectDiscovery, identity: Identity):
        return identity.discover(data.root_path)

    @app.get("/api/v1/publication-schema", tags=["Web pública"])
    def publication_schema():
        return Publication.model_json_schema()

    @app.get("/api/v1/projects/{project_id}/publication", tags=["Web pública"])
    def publication_view(project_id: str, tools: Tools):
        return Publications(tools).view(project_id)

    @app.put("/api/v1/projects/{project_id}/publication", tags=["Web pública"])
    def publication_save(project_id: str, data: PublicationEdit, tools: Tools):
        return Publications(tools).save(project_id, data)

    @app.get("/api/v1/projects/{project_id}/publication/export", tags=["Web pública"])
    def publication_export(project_id: str, tools: Tools):
        return Response(Publications(tools).export(project_id), media_type="application/zip",
                        headers={"Content-Disposition": 'attachment; filename="publication.zip"'})

    @app.get("/api/v1/projects/{project_id}/identity", tags=["Metadatos de proyecto"])
    def identify_project(project_id: str, identity: Identity):
        return identity.view(project_id)

    @app.post("/api/v1/projects/{project_id}/metadata/{action}/preview", tags=["Metadatos de proyecto"])
    def preview_metadata(
        project_id: str, action: Literal["write", "load"], data: ManifestAction, identity: Identity
    ):
        return identity.preview(project_id, action, data)

    @app.post("/api/v1/projects/{project_id}/metadata/{action}", tags=["Metadatos de proyecto"])
    def apply_metadata(
        project_id: str,
        action: Literal["write", "load"],
        data: ManifestAction,
        identity: Identity,
        operation_key: OperationKey,
        confirmation: Confirmation = None,
    ):
        return identity.apply(project_id, action, data, operation_key, confirmation)

    @app.get("/api/v1/projects/{project_id}/git-graph", tags=["Herramientas de proyecto"])
    def project_graph(project_id: str, tools: Tools, repository_id: str | None = None):
        try:
            with tools.repository_scope(project_id, repository_id):
                graph_image(tools, project_id)
            query = "&repository_id=" + repository_id if repository_id else ""
            return {
                "available": True,
                "generator": "git-big-picture",
                "svg_url": f"/api/v1/projects/{project_id}/git-graph/image?format=svg{query}",
                "png_url": f"/api/v1/projects/{project_id}/git-graph/image?format=png{query}",
            }
        except DomainError as exc:
            return {"available": False, "generator": "git-big-picture", "message": exc.message}

    @app.get("/api/v1/projects/{project_id}/git-graph/image", tags=["Herramientas de proyecto"])
    def project_graph_image(
        project_id: str, tools: Tools, format: Literal["svg", "png"] = "svg", download: bool = False,
        repository_id: str | None = None,
    ):
        with tools.repository_scope(project_id, repository_id):
            path = graph_image(tools, project_id, format)
        response = FileResponse(
            path,
            media_type="image/svg+xml" if format == "svg" else "image/png",
            filename=f"projectbench-git.{format}" if download else None,
        )
        response.headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
        return response

    @app.get("/api/v1/projects/{project_id}", tags=["Proyectos"])
    def project(project_id: str, service: Service):
        return service.project(project_id)

    @app.get("/api/v1/projects/{project_id}/files", tags=["Herramientas de proyecto"])
    def project_files(project_id: str, tools: Tools, path: str = "."):
        return tools.files(project_id, path)

    @app.get("/api/v1/projects/{project_id}/activity", tags=["Herramientas de proyecto"])
    def project_activity(project_id: str, tools: Tools):
        return tools.activity(project_id)

    @app.get("/api/v1/projects/{project_id}/file-preview", tags=["Herramientas de proyecto"])
    def project_file_preview(project_id: str, tools: Tools, path: str):
        return tools.preview_file(project_id, path)

    @app.get("/api/v1/projects/{project_id}/file", tags=["Herramientas de proyecto"])
    def project_file(project_id: str, tools: Tools, path: str):
        file = tools.file(project_id, path)
        return FileResponse(file, filename=file.name, media_type="application/octet-stream")

    @app.post("/api/v1/projects/{project_id}/open-folder", tags=["Herramientas de proyecto"])
    def open_project_folder(project_id: str, tools: Tools, request: Request):
        require(
            is_loopback(request),
            "local_action",
            "Desde otro dispositivo usa la vista Carpeta o descarga un archivo.",
            403,
        )
        _, root = tools.root(project_id)
        require(os.name == "nt", "unsupported_system", "La apertura en el Explorador requiere Windows.", 409)
        os.startfile(str(root))
        return {"opened": True}

    @app.get("/api/v1/projects/{project_id}/git", tags=["Herramientas de proyecto"])
    def project_git(project_id: str, tools: Tools, repository_id: str | None = None):
        with tools.repository_scope(project_id, repository_id):
            return tools.git(project_id)

    @app.get("/api/v1/projects/{project_id}/tools", tags=["Herramientas de proyecto"])
    def project_tools(project_id: str, tools: Tools, repository_id: str | None = None):
        with tools.repository_scope(project_id, repository_id):
            return tools.overview(project_id)

    @app.put("/api/v1/projects/{project_id}/tools", tags=["Herramientas de proyecto"])
    def configure_project_tools(project_id: str, data: ToolConfiguration, tools: Tools, repository_id: str | None = None):
        with tools.repository_scope(project_id, repository_id):
            return tools.configure(project_id, data)

    @app.post("/api/v1/projects/{project_id}/runs/preview", tags=["Herramientas de proyecto"])
    def preview_project_run(project_id: str, data: ToolRun, tools: Tools, repository_id: str | None = None):
        with tools.repository_scope(project_id, repository_id):
            return tools.preview(project_id, data)

    @app.post("/api/v1/projects/{project_id}/runs", tags=["Herramientas de proyecto"])
    def start_project_run(
        project_id: str,
        data: ToolRun,
        tools: Tools,
        operation_key: OperationKey,
        confirmation: Confirmation = None,
        repository_id: str | None = None,
    ):
        with tools.repository_scope(project_id, repository_id):
            return tools.start(project_id, data, operation_key, confirmation)

    @app.get("/api/v1/projects/{project_id}/structure", tags=["Estructura de proyecto"])
    def structure_view(project_id: str, tools: Tools):
        return ProjectStructure(tools.store, tools).view(project_id)

    @app.put("/api/v1/projects/{project_id}/structure", tags=["Estructura de proyecto"])
    def structure_edit(project_id: str, data: WorkspaceEdit, tools: Tools):
        return ProjectStructure(tools.store, tools).edit(project_id, data)

    @app.post("/api/v1/projects/{project_id}/structure/material-link", tags=["Estructura de proyecto"])
    def structure_link_material(project_id: str, data: MaterialLink, tools: Tools):
        return ProjectStructure(tools.store, tools).link_material(project_id, data)

    @app.post("/api/v1/projects/{project_id}/structure/prepare/preview", tags=["Estructura de proyecto"])
    def structure_preview(project_id: str, data: StructurePrepare, tools: Tools):
        plan = ProjectStructure(tools.store, tools).prepare_plan(project_id, data)
        return {"plan": plan, "confirmation_token": tools.store.confirmations.issue("structure-prepare", plan)}

    @app.post("/api/v1/projects/{project_id}/structure/prepare", tags=["Estructura de proyecto"])
    def structure_prepare(project_id: str, data: StructurePrepare, tools: Tools, confirmation: Confirmation = None):
        return ProjectStructure(tools.store, tools).prepare(project_id, data, confirmation)

    @app.put("/api/v1/projects/{project_id}/structure/document", tags=["Estructura de proyecto"])
    def structure_document(project_id: str, data: WorkspaceDocument, tools: Tools):
        return ProjectStructure(tools.store, tools).document(project_id, data)

    @app.get("/api/v1/projects/{project_id}/structure/document", tags=["Estructura de proyecto"])
    def structure_read_document(project_id: str, path: str, tools: Tools):
        from .project_structure import digest
        target = tools.file(project_id, path)
        result = tools.preview_file(project_id, path)
        result["digest"] = digest(target.read_bytes())
        return result

    @app.get("/api/v1/projects/{project_id}/structure/media", tags=["Estructura de proyecto"])
    def structure_media(project_id: str, path: str, tools: Tools):
        file = tools.file(project_id, path)
        allowed = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}
        require(file.suffix.lower() in allowed and file.stat().st_size <= 10 * 1024 * 1024,
                "media_type", "Formato o tamaño no admitido para previsualización.")
        return FileResponse(file, media_type=allowed[file.suffix.lower()],
                            headers={"Content-Security-Policy": "default-src 'none'; sandbox"})

    @app.post("/api/v1/projects/{project_id}/stable/preview", tags=["Estabilidad local"])
    def stable_preview(project_id: str, data: StableRequest, tools: Tools):
        plan = ProjectStructure(tools.store, tools).stable_plan(project_id, data)
        public = {**plan, "files": {p: {"sha256": info["sha256"]} for p, info in plan["files"].items()}}
        return {"plan": public, "confirmation_token": tools.store.confirmations.issue("save-stable", plan)}

    @app.post("/api/v1/projects/{project_id}/stable", tags=["Estabilidad local"])
    def stable_save(project_id: str, data: StableRequest, tools: Tools, operation_key: OperationKey,
                    confirmation: Confirmation = None):
        return ProjectStructure(tools.store, tools).save_stable(project_id, data, operation_key, confirmation)

    @app.get("/api/v1/projects/{project_id}/stable/{marker_id}", tags=["Estabilidad local"])
    def stable_compare(project_id: str, marker_id: str, tools: Tools):
        return ProjectStructure(tools.store, tools).marker(project_id, marker_id)

    @app.post("/api/v1/projects/{project_id}/stable-restore/preview", tags=["Estabilidad local"])
    def stable_restore_preview(project_id: str, data: StableRestore, tools: Tools):
        plan = ProjectStructure(tools.store, tools).restore_plan(project_id, data)
        return {"plan": plan, "confirmation_token": tools.store.confirmations.issue("stable-restore", plan)}

    @app.post("/api/v1/projects/{project_id}/stable-restore", tags=["Estabilidad local"])
    def stable_restore(project_id: str, data: StableRestore, tools: Tools, confirmation: Confirmation = None):
        return ProjectStructure(tools.store, tools).restore(project_id, data, confirmation)

    @app.post("/api/v1/projects/{project_id}/runs/{run_id}/retry-tracking", tags=["Estabilidad local"])
    def retry_tracking(project_id: str, run_id: str, tools: Tools):
        record = tools.get_run(project_id, run_id)
        require(record["status"] not in {"queued", "running"}, "run_pending", "La ejecución aún no ha terminado.", 409)
        require(record["action"].startswith("git-"), "run_scope", "Esta ejecución no es Git.")
        result = ProjectStructure(tools.store, tools).observe_run(record)
        from .project_tools import atomic_json as save_run
        record["project_tracking"] = result
        record.pop("output", None)
        save_run(tools.directory / (run_id + ".json"), record)
        return result

    @app.get("/api/v1/projects/{project_id}/runs/{run_id}", tags=["Herramientas de proyecto"])
    def project_run(project_id: str, run_id: str, tools: Tools):
        return tools.get_run(project_id, run_id)

    @app.post("/api/v1/projects/{project_id}/runs/{run_id}/stop", tags=["Herramientas de proyecto"])
    def stop_project_run(project_id: str, run_id: str, tools: Tools):
        return tools.stop(project_id, run_id)

    @app.patch("/api/v1/projects/{project_id}", tags=["Proyectos"])
    def update_project(project_id: str, data: ProjectUpdate, service: Service):
        return service.update("projects", project_id, data)

    @app.post("/api/v1/projects/{project_id}/parts", status_code=201, tags=["Partes"])
    def create_part(project_id: str, data: PartCreate, service: Service):
        return service.create_part(project_id, data)

    @app.patch("/api/v1/parts/{part_id}", tags=["Partes"])
    def update_part(part_id: str, data: PartUpdate, service: Service):
        return service.update("parts", part_id, data)

    @app.get("/api/v1/parts/{part_id}", tags=["Partes"])
    def part(part_id: str, service: Service):
        with service.db.transaction(False) as connection:
            value = service.get(connection, "parts", part_id)
            value["location_id"] = connection.execute(
                "SELECT id FROM locations WHERE part_id=? AND is_default=1", (part_id,)
            ).fetchone()[0]
            return value

    @app.post("/api/v1/part-relations", status_code=201, tags=["Partes"])
    def relate(data: PartRelation, service: Service):
        return service.relate_parts(data)

    @app.get("/api/v1/projects/{project_id}/versions", tags=["Versiones"])
    def project_versions(project_id: str, service: Service):
        return service.version_history(project_id=project_id)

    @app.get("/api/v1/parts/{part_id}/versions", tags=["Versiones"])
    def part_versions(part_id: str, service: Service):
        return service.version_history(part_id=part_id)

    @app.post("/api/v1/projects/{project_id}/version/preview", tags=["Versiones"])
    def preview_project_version(project_id: str, data: VersionChange, service: Service):
        return service.preview_version("projects", project_id, data)

    @app.post("/api/v1/projects/{project_id}/version", tags=["Versiones"])
    def set_project_version(
        project_id: str,
        data: VersionChange,
        service: Service,
        operation_key: OperationKey,
        confirmation: Confirmation = None,
    ):
        return service.change_version("projects", project_id, data, operation_key, confirmation)

    @app.post("/api/v1/parts/{part_id}/version/preview", tags=["Versiones"])
    def preview_part_version(part_id: str, data: VersionChange, service: Service):
        return service.preview_version("parts", part_id, data)

    @app.post("/api/v1/parts/{part_id}/version", tags=["Versiones"])
    def set_part_version(
        part_id: str,
        data: VersionChange,
        service: Service,
        operation_key: OperationKey,
        confirmation: Confirmation = None,
    ):
        return service.change_version("parts", part_id, data, operation_key, confirmation)

    @app.get("/api/v1/variants", tags=["Inventario"])
    def variants(
        service: Service,
        q: str = "",
        category: str | None = None,
        tag: str | None = None,
        spec_key: str | None = None,
        spec_value: str | None = None,
        archived: bool = False,
        limit: PageSize = 100,
        offset: Offset = 0,
    ):
        return service.variants(q, category, tag, spec_key, spec_value, archived, limit, offset)

    @app.post("/api/v1/variants", status_code=201, tags=["Inventario"])
    def create_variant(data: VariantCreate, service: Service):
        return service.create_variant(data)

    @app.get("/api/v1/variants/{variant_id}", tags=["Inventario"])
    def variant(variant_id: str, service: Service):
        return service.variant(variant_id)

    @app.patch("/api/v1/variants/{variant_id}", tags=["Inventario"])
    def update_variant(variant_id: str, data: VariantUpdate, service: Service):
        return service.update("variants", variant_id, data)

    @app.get("/api/v1/conditions", tags=["Inventario"])
    def conditions(service: Service):
        return service.conditions()

    @app.post("/api/v1/conditions", status_code=201, tags=["Inventario"])
    def create_condition(data: ConditionCreate, service: Service):
        return service.create_condition(data)

    @app.put("/api/v1/conditions/{condition_id}", tags=["Inventario"])
    def update_condition(condition_id: str, data: ConditionCreate, service: Service):
        return service.update_condition(condition_id, data)

    @app.get("/api/v1/locations", tags=["Ubicaciones"])
    def locations(service: Service, project_id: str | None = None):
        return service.locations(project_id)

    @app.post("/api/v1/locations", status_code=201, tags=["Ubicaciones"])
    def create_location(data: LocationCreate, service: Service):
        return service.create_location(data)

    @app.put("/api/v1/locations/{location_id}", tags=["Ubicaciones"])
    def update_location(location_id: str, data: LocationUpdate, service: Service):
        return service.update_location(location_id, data)

    @app.get("/api/v1/balances", tags=["Existencias"])
    def balances(
        service: Service,
        variant_id: str | None = None,
        project_id: str | None = None,
        location_id: str | None = None,
    ):
        return service.balances(variant_id=variant_id, project_id=project_id, location_id=location_id)

    @app.post("/api/v1/balances/verify", tags=["Existencias"])
    def verify(data: Verification, service: Service):
        return service.verify_balance(data)

    @app.post("/api/v1/movements/preview", tags=["Movimientos"])
    def preview_movement(data: MovementCreate, service: Service):
        return service.preview("movement", data.model_dump(mode="json"))

    @app.post("/api/v1/movements", status_code=201, tags=["Movimientos"])
    def movement(
        data: MovementCreate, service: Service, operation_key: OperationKey, confirmation: Confirmation = None
    ):
        return service.move(data, operation_key, confirmation)

    @app.post("/api/v1/movements/batch/preview", tags=["Movimientos"])
    def preview_batch(data: MovementBatch, service: Service):
        return service.preview("batch", data.model_dump(mode="json"))

    @app.post("/api/v1/movements/batch", status_code=201, tags=["Movimientos"])
    def batch(
        data: MovementBatch, service: Service, operation_key: OperationKey, confirmation: Confirmation = None
    ):
        return service.batch(data, operation_key, confirmation)

    @app.get("/api/v1/movements", tags=["Movimientos"])
    def movements(
        service: Service,
        variant_id: str | None = None,
        project_id: str | None = None,
        limit: PageSize = 100,
        offset: Offset = 0,
    ):
        return service.movements(variant_id, project_id, limit, offset)

    @app.post("/api/v1/movements/{movement_id}/reverse/preview", tags=["Movimientos"])
    def preview_reverse(movement_id: str, data: ReverseMovement, service: Service):
        return service.preview("reverse", {"id": movement_id, "reason": data.reason})

    @app.post("/api/v1/movements/{movement_id}/reverse", tags=["Movimientos"])
    def reverse(
        movement_id: str,
        data: ReverseMovement,
        service: Service,
        operation_key: OperationKey,
        confirmation: Confirmation = None,
    ):
        return service.reverse(movement_id, data.reason, operation_key, confirmation)

    @app.post("/api/v1/projects/{project_id}/needs", status_code=201, tags=["Materiales"])
    def create_need(project_id: str, data: NeedCreate, service: Service):
        return service.add_need(project_id, data)

    @app.put("/api/v1/needs/{need_id}", tags=["Materiales"])
    def update_need(need_id: str, data: NeedUpdate, service: Service):
        return service.update_need(need_id, data)

    @app.delete("/api/v1/needs/{need_id}", tags=["Materiales"])
    def remove_need(need_id: str, service: Service):
        return service.remove_need(need_id)

    @app.get("/api/v1/projects/{project_id}/materials", tags=["Materiales"])
    def materials(project_id: str, service: Service):
        return service.materials(project_id)

    @app.post("/api/v1/documents", status_code=201, tags=["Documentos"])
    def create_document(data: DocumentCreate, service: Service):
        return Documents(service).create(data)

    @app.get("/api/v1/documents", tags=["Documentos"])
    def documents(service: Service, owner_type: str | None = None, owner_id: str | None = None):
        return Documents(service).list(owner_type, owner_id)

    @app.post(
        "/api/v1/documents/upload", status_code=201, tags=["Documentos"], max_body_size=50 * 1024 * 1024
    )
    def upload_document(
        service: Service,
        owner_type: str,
        owner_id: str,
        label: str,
        filename: str,
        content: Annotated[bytes, Body(media_type="application/octet-stream")],
    ):
        require(
            owner_type in {"project", "part", "variant", "movement"},
            "invalid_owner",
            "Tipo de propietario inválido.",
        )
        return Documents(service).upload(owner_type, owner_id, label, filename, content)

    @app.get("/api/v1/documents/{document_id}/file", tags=["Documentos"])
    def document_file(document_id: str, service: Service):
        path, filename = Documents(service).file(document_id)
        return FileResponse(path, filename=filename, content_disposition_type="attachment")

    @app.post("/api/v1/backups", status_code=201, tags=["Copias"])
    def backup(service: Service):
        return Backups(service).create()

    @app.get("/api/v1/backups/{backup_id}/file", tags=["Copias"])
    def backup_file(backup_id: str, service: Service):
        path = Backups(service).file(backup_id)
        return FileResponse(path, filename=path.name)

    @app.get("/api/v1/events", tags=["Historial"])
    def events(service: Service, after: Offset = 0, limit: PageSize = 100, latest: bool = False):
        return service.events(after, limit, latest)

    @app.get("/api/v1/settings/{key}", tags=["Configuración"])
    def setting(key: str, service: Service):
        require(
            key in {"locale", "theme", "preferences", "project_path"}, "unknown_setting", "Configuración no disponible.", 404
        )
        return {"key": key, "value": service.get_project_path() if key == "project_path" else service.get_setting(key, {})}

    @app.put("/api/v1/settings/{key}", tags=["Configuración"])
    def save_setting(key: str, value: dict, service: Service):
        require(
            key in {"locale", "theme", "preferences", "project_path"}, "unknown_setting", "Configuración no disponible.", 404
        )
        return {"key": key, "value": service.set_project_path(value) if key == "project_path" else service.set_setting(key, value)}

    @app.post("/api/v1/imports/catalog/preview", tags=["Intercambio"])
    def preview_import(data: CatalogImport, service: Service):
        return service.preview_import(data)

    @app.post("/api/v1/imports/variants-csv/preview", tags=["Intercambio"])
    def preview_csv(service: Service, content: Annotated[str, Body(media_type="text/csv")]):
        data = catalog_from_csv(content)
        return {**service.preview_import(data), "payload": data.model_dump(mode="json")}

    @app.post("/api/v1/imports/catalog", tags=["Intercambio"])
    def import_catalog(
        data: CatalogImport, service: Service, operation_key: OperationKey, confirmation: Confirmation = None
    ):
        return service.import_catalog(data, operation_key, confirmation)

    @app.get("/api/v1/exports/catalog.json", tags=["Intercambio"])
    def export_catalog(service: Service):
        with service.db.transaction(False) as connection:
            projects = [
                ProjectCreate.model_validate({k: p[k] for k in ProjectCreate.model_fields if k in p}).model_dump(
                    mode="json"
                )
                for p in (
                    service.get(connection, "projects", row[0])
                    for row in connection.execute("SELECT id FROM projects")
                )
            ]
            variants = [
                VariantCreate.model_validate({k: v[k] for k in VariantCreate.model_fields}).model_dump(
                    mode="json"
                )
                for v in (
                    service.get(connection, "variants", row[0])
                    for row in connection.execute("SELECT id FROM variants")
                )
            ]
        return {
            "format": "projectbench.catalog",
            "schema_version": 1,
            "projects": projects,
            "variants": variants,
        }

    @app.get("/api/v1/exports/variants.csv", tags=["Intercambio"])
    def export_csv(service: Service):
        fields = [
            "id",
            "name",
            "family",
            "part_number",
            "manufacturer",
            "category",
            "subcategory",
            "package",
            "tags",
            "references",
            "specs",
        ]
        stream = io.StringIO(newline="")
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        with service.db.transaction(False) as connection:
            for record in connection.execute("SELECT id FROM variants ORDER BY name,id"):
                item = service.get(connection, "variants", record[0])
                writer.writerow(
                    {k: encode(item[k]) if isinstance(item[k], (dict, list)) else item[k] for k in fields}
                )
        return Response(
            "\ufeff" + stream.getvalue(),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="projectbench-variants.csv"'},
        )

    # Compatibilidad con el prototipo ya creado; estos valores no modifican versiones de proyectos.
    @app.get("/api/prototype/health", include_in_schema=False)
    def prototype_health():
        return {"ok": True, "protocol": 1, "prototype": False, "application_version": __version__}

    @app.post("/api/prototype/hello", include_in_schema=False)
    def hello(data: ClientHello, request: Request, service: Service):
        width, height = data.viewport.get("width"), data.viewport.get("height")
        require(
            type(width) is int and type(height) is int and 1 <= width <= 32768 and 1 <= height <= 32768,
            "invalid_viewport",
            "Dimensiones de pantalla inválidas.",
        )
        layout = (
            data.requested_layout
            if data.requested_layout != "auto"
            else "compact"
            if width < 760
            else "medium"
            if width < 1120
            else "wide"
        )
        return {
            "protocol": 1,
            "prototype": False,
            "application_version": __version__,
            "server": "ProjectBench",
            "client_id": data.client_id,
            "client_label": "Cliente web",
            "layout": layout,
            "viewport": {"width": width, "height": height},
            "access": "local" if is_loopback(request) else "lan",
            "server_time": now(),
            "demo_version": service.get_setting("demo.version"),
        }

    @app.post("/api/prototype/version", include_in_schema=False)
    def demo_version(data: DemoVersion, service: Service):
        require(
            False,
            "version_locked",
            "El editor de prueba está retirado. Las versiones se gestionan mediante un cambio confirmado.",
            409,
        )

    return app
