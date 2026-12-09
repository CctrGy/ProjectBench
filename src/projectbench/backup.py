from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path

from .database import SCHEMA_VERSION, Database, encode
from .errors import require
from .store import Store, identifier


class Backups:
    def __init__(self, store):
        self.store = store
        self.folder = store.db.data_dir / "backups"

    def create(self):
        self.folder.mkdir(exist_ok=True)
        key = identifier()
        destination = self.folder / (key + ".zip")
        try:
            with tempfile.TemporaryDirectory(prefix="snapshot-", dir=self.folder) as temporary:
                snapshot = Path(temporary) / "projectbench.sqlite3"
                self.store.db.snapshot(snapshot)
                manifest = {
                    "format": "projectbench.backup",
                    "schema_version": SCHEMA_VERSION,
                    "documents": [],
                    "external_links": [],
                }
                with (
                    closing(sqlite3.connect(snapshot)) as connection,
                    zipfile.ZipFile(destination, "x", zipfile.ZIP_DEFLATED) as archive,
                ):
                    connection.row_factory = sqlite3.Row
                    require(
                        self.store.check_integrity(connection)["ok"],
                        "backup_integrity",
                        "Los saldos no coinciden con el historial; revisa la base antes de copiar.",
                        409,
                    )
                    archive.write(snapshot, "projectbench.sqlite3")
                    for row in connection.execute("SELECT * FROM documents"):
                        if row["mode"] == "copy":
                            path = Path(row["stored_path"])
                            require(
                                path.is_file(),
                                "backup_document_missing",
                                "Falta un documento copiado; la copia se cancela.",
                                409,
                            )
                            content = path.read_bytes()
                            digest = hashlib.sha256(content).hexdigest()
                            require(
                                digest == row["sha256"],
                                "backup_document_changed",
                                "Un documento copiado cambió fuera de ProjectBench; revísalo antes de la copia.",
                                409,
                            )
                            name = "documents/" + row["id"] + "/" + row["filename"]
                            archive.writestr(name, content)
                            manifest["documents"].append({"id": row["id"], "entry": name, "sha256": digest})
                        else:
                            manifest["external_links"].append({"id": row["id"], "source": row["source"]})
                    archive.writestr("manifest.json", encode(manifest))
            return {
                "id": key,
                "filename": destination.name,
                "documents": len(manifest["documents"]),
                "external_links": len(manifest["external_links"]),
            }
        except BaseException:
            destination.unlink(missing_ok=True)
            raise

    def file(self, key):
        # IDs no son rutas; rechazar separadores incluso en llamadas de servicio.
        require(
            key and all(c in "abcdef0123456789-" for c in key), "invalid_backup_id", "ID de copia no válido."
        )
        path = self.folder / (key + ".zip")
        require(path.is_file(), "not_found", "No se encontró la copia.", 404)
        return path


def restore(archive_path: Path, destination: Path):
    """Restaurar solo en una carpeta nueva. Nunca sobrescribir una base abierta."""
    destination = destination.resolve()
    require(
        not destination.exists(),
        "restore_destination_exists",
        "El destino de restauración debe ser una carpeta nueva.",
        409,
    )
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), "invalid_backup", "La copia contiene entradas duplicadas.")
        require(
            sum(i.file_size for i in archive.infolist()) <= 2 * 1024**3,
            "backup_too_large",
            "La copia supera el límite de restauración.",
        )
        require(
            "manifest.json" in names and "projectbench.sqlite3" in names,
            "invalid_backup",
            "La copia no tiene manifiesto o base.",
        )
        manifest = json.loads(archive.read("manifest.json"))
        require(
            manifest.get("format") == "projectbench.backup"
            and manifest.get("schema_version") == SCHEMA_VERSION,
            "invalid_backup",
            "Formato o esquema de copia no compatible.",
        )
        allowed = {"manifest.json", "projectbench.sqlite3"} | {r["entry"] for r in manifest["documents"]}
        require(set(names) == allowed, "invalid_backup", "La copia contiene archivos inesperados.")
        destination.mkdir(parents=True)
        try:
            db_path = destination / "projectbench.sqlite3"
            db_path.write_bytes(archive.read("projectbench.sqlite3"))
            with closing(sqlite3.connect(db_path)) as connection:
                require(
                    connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok",
                    "invalid_backup",
                    "La base no supera la comprobación de integridad.",
                )
                require(
                    connection.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION,
                    "invalid_backup",
                    "Versión de esquema inesperada.",
                )
                require(
                    not connection.execute("PRAGMA foreign_key_check").fetchall(),
                    "invalid_backup",
                    "La copia contiene relaciones rotas.",
                )
                require(
                    Store.check_integrity(connection)["ok"],
                    "invalid_backup",
                    "Los saldos de la copia no coinciden con el historial.",
                )
                expected = {r[0] for r in connection.execute("SELECT id FROM documents WHERE mode='copy'")}
                require(
                    expected == {r["id"] for r in manifest["documents"]},
                    "invalid_backup",
                    "El inventario documental no coincide con la base.",
                )
                for document in manifest["documents"]:
                    record = connection.execute(
                        "SELECT filename,sha256 FROM documents WHERE id=?", (document["id"],)
                    ).fetchone()
                    require(
                        all(c in "abcdef0123456789-" for c in document["id"]),
                        "invalid_backup",
                        "ID documental inválido.",
                    )
                    require(
                        Path(record[0]).name == record[0] and "/" not in record[0] and "\\" not in record[0],
                        "invalid_backup",
                        "Nombre documental inválido.",
                    )
                    content = archive.read(document["entry"])
                    digest = hashlib.sha256(content).hexdigest()
                    require(
                        digest == document["sha256"] == record[1],
                        "invalid_backup",
                        "Un documento de la copia no coincide con su hash.",
                    )
                    target = destination / "documents" / document["id"] / record[0]
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(content)
                    connection.execute(
                        "UPDATE documents SET stored_path=? WHERE id=?", (str(target), document["id"])
                    )
                connection.execute("UPDATE events SET exported=0")
                connection.commit()
        except BaseException:
            # Solo se elimina la carpeta nueva creada por esta restauración, nunca el destino existente.
            if destination.is_dir() and db_path.parent == destination:
                shutil.rmtree(destination)
            raise
    Database(destination).initialize()
    return destination / "projectbench.sqlite3"
