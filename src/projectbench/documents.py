from __future__ import annotations

import hashlib
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from .database import now
from .errors import DomainError, require
from .store import identifier, insert, row_json

OWNER_TABLES = {"project": "projects", "part": "parts", "variant": "variants", "movement": "movements"}
MAX_DOCUMENT = 50 * 1024 * 1024


class Documents:
    def __init__(self, store):
        self.store = store

    def create(self, data, source_label=None):
        created = None
        try:
            with self.store.write() as connection:
                owner = self.store.get(connection, OWNER_TABLES[data.owner_type], data.owner_id)
                key = identifier()
                is_url = urlsplit(data.source).scheme in {"http", "https"}
                source = None if is_url else Path(data.source).expanduser().resolve()
                if source:
                    require(source.is_file(), "document_missing", "El archivo de origen no existe.", 404)
                filename = Path(urlsplit(data.source).path).name if is_url else source.name
                filename = filename or "documento"
                stored, digest = None, None
                if data.mode == "copy":
                    require(
                        source is not None,
                        "copy_requires_file",
                        "Para copiar se necesita un archivo local; las URLs se enlazan.",
                    )
                    require(
                        source.stat().st_size <= MAX_DOCUMENT,
                        "document_too_large",
                        "El archivo supera el límite de 50 MiB.",
                        413,
                    )
                    if data.owner_type in {"project", "part"}:
                        project = (
                            owner
                            if data.owner_type == "project"
                            else self.store.get(connection, "projects", owner["project_id"])
                        )
                        root = Path(project["root_path"]).resolve()
                        directory = (root / ".docs").resolve()
                        require(
                            directory.is_relative_to(root),
                            "invalid_document_path",
                            ".docs no debe apuntar fuera de la raíz del proyecto.",
                        )
                    else:
                        directory = self.store.db.data_dir / "documents" / key
                    directory.mkdir(parents=True, exist_ok=True)
                    target = directory / (key + "-" + source.name)
                    with source.open("rb") as reader, target.open("xb") as writer:
                        created = target
                        shutil.copyfileobj(reader, writer)
                    stored = str(target)
                    digest = hashlib.sha256(target.read_bytes()).hexdigest()
                insert(
                    connection,
                    "documents",
                    {
                        "id": key,
                        data.owner_type + "_id": data.owner_id,
                        "label": data.label,
                        "mode": data.mode,
                        "source": source_label or (str(source) if source else data.source),
                        "stored_path": stored,
                        "sha256": digest,
                        "filename": filename,
                        "created_at": now(),
                    },
                )
                self.store.event(
                    connection,
                    "document.created",
                    "document",
                    key,
                    {"owner_type": data.owner_type, "owner_id": data.owner_id, "mode": data.mode},
                )
                return self.store.get(connection, "documents", key)
        except BaseException as exc:
            if created:
                created.unlink(missing_ok=True)
            if isinstance(exc, OSError):
                raise DomainError(
                    "document_io", "No se pudo leer o copiar el archivo solicitado.", 409
                ) from exc
            raise

    def list(self, owner_type=None, owner_id=None):
        with self.store.db.transaction(False) as connection:
            query, values = "SELECT * FROM documents", []
            if owner_type:
                require(
                    owner_type in OWNER_TABLES and owner_id,
                    "invalid_owner",
                    "Indica tipo de propietario e ID válidos.",
                )
                query += " WHERE " + owner_type + "_id=?"
                values.append(owner_id)
            return [row_json(r) for r in connection.execute(query + " ORDER BY created_at,id", values)]

    def file(self, key):
        with self.store.db.transaction(False) as connection:
            value = self.store.get(connection, "documents", key)
        path = value["stored_path"] or value["source"]
        require(
            urlsplit(path).scheme not in {"http", "https"},
            "external_document",
            "Este documento es un enlace externo, no un archivo descargable.",
        )
        file = Path(path)
        require(
            file.is_file(), "document_missing", "El archivo enlazado o copiado ya no está disponible.", 404
        )
        return file, value["filename"]

    def upload(self, owner_type, owner_id, label, filename, content):
        from .models import DocumentCreate

        require(
            filename
            and len(filename) <= 255
            and filename not in {".", ".."}
            and not any(character in filename for character in '<>:"/\\|?*\0')
            and not filename.endswith((".", " "))
            and filename.split(".")[0].upper()
            not in {
                "CON",
                "PRN",
                "AUX",
                "NUL",
                *(f"COM{i}" for i in range(1, 10)),
                *(f"LPT{i}" for i in range(1, 10)),
            },
            "invalid_filename",
            "El nombre de archivo no debe contener rutas.",
        )
        require(
            len(content) <= MAX_DOCUMENT, "document_too_large", "El archivo supera el límite de 50 MiB.", 413
        )
        folder = self.store.db.data_dir / "uploads"
        folder.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="upload-", dir=folder) as temporary:
            path = Path(temporary) / filename
            path.write_bytes(content)
            return self.create(
                DocumentCreate(
                    owner_type=owner_type, owner_id=owner_id, label=label, mode="copy", source=str(path)
                ),
                source_label="upload:" + filename,
            )
