"""Review/apply project structure through the running local API, preserving pre-migration files."""
from __future__ import annotations

import argparse
import json
import uuid
import zipfile
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen

from projectbench.config import default_data_dir


def request(path, body=None, headers=None):
    raw = json.dumps(body).encode() if body is not None else None
    call = Request("http://127.0.0.1:8765/api/v1/" + path, data=raw,
                   headers={"Content-Type": "application/json", **(headers or {})})
    with urlopen(call, timeout=90) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Apply the reviewed folder preparation.")
    parser.add_argument("--backup-dir", type=Path)
    args = parser.parse_args()
    projects, offset = [], 0
    while True:
        page = request(f"projects?limit=1000&offset={offset}")
        projects.extend(page["items"])
        offset += len(page["items"])
        if not page["items"] or offset >= page["total"]:
            break
    backup_dir = args.backup_dir or default_data_dir() / "backups" / ("structure-" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8])
    if args.apply:
        backup_dir.mkdir(parents=True, exist_ok=False)
        database_backup = request("backups", {})
        (backup_dir / "database-backup.json").write_text(json.dumps(database_backup, indent=2), encoding="utf-8")
    for item in projects:
        project = request("projects/" + item["id"])
        root = Path(project["root_path"]).resolve()
        folders = [".project", ".docs/api", ".docs/cli", ".docs/protocols", ".docs/guides", ".docs/media"]
        if "hardware" in project["classification"]["domains"] or request("projects/" + item["id"] + "/materials")["needs"]:
            folders.append(".hardware")
        body = {"expected_revision": project["revision"], "folders": folders}
        preview = request("projects/" + item["id"] + "/structure/prepare/preview", body)
        print(json.dumps({"project": item["name"], "plan": preview["plan"]}, ensure_ascii=False))
        if not args.apply:
            continue
        # Snapshot common files and the registered record before any project-owned write.
        with zipfile.ZipFile(backup_dir / (item["id"] + ".zip"), "x", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("registered-project.json", json.dumps(project, ensure_ascii=False, indent=2))
            total = 0
            for name in (".project", ".docs", ".hardware", ".tools", ".data", ".version"):
                target = root / name
                paths = [target] if target.is_file() else target.rglob("*") if target.is_dir() else []
                for path in paths:
                    if path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root):
                        total += path.stat().st_size
                        if total > 200 * 1024 * 1024:
                            raise RuntimeError("Los archivos comunes superan el límite de copia de 200 MiB; no se ha preparado este proyecto.")
                        archive.write(path, "project/" + path.relative_to(root).as_posix())
        result = request("projects/" + item["id"] + "/structure/prepare", body,
                         {"X-Confirmation-Token": preview["confirmation_token"]})
        project = request("projects/" + item["id"])
        # Review and adopt existing ProjectBench metadata explicitly; source files were backed up above.
        body = {"expected_revision": project["revision"]}
        preview = request("projects/" + item["id"] + "/metadata/write/preview", body)
        request("projects/" + item["id"] + "/metadata/write", body,
                {"X-Confirmation-Token": preview["confirmation_token"], "Idempotency-Key": str(uuid.uuid4())})
        state = request("projects/" + item["id"] + "/structure")
        print(json.dumps({"project": item["name"], "prepared": result["prepared"],
                          "repositories": len(state["workspace"]["repositories"]),
                          "sections": len(state["workspace"]["sections"]), "sync": state["metadata_sync"]["status"]}, ensure_ascii=False))
    if args.apply:
        print(json.dumps({"backup_directory": str(backup_dir)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
