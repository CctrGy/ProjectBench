from __future__ import annotations

import argparse
import json
from pathlib import Path

from .backup import Backups, restore
from .config import Settings
from .errors import DomainError
from .models import ProjectCreate
from .network import configured_host, read_network
from .store import Store


def main(argv=None):
    parser = argparse.ArgumentParser(description="ProjectBench: API y base de datos del taller.")
    parser.add_argument(
        "--data-dir", type=Path, help="Directorio de datos; por defecto LOCALAPPDATA/ProjectBench/data."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="Crear o migrar la base de datos.")
    init.add_argument(
        "--register-self", type=Path, help="Registrar ProjectBench como proyecto, sin asignar versión."
    )
    serve = commands.add_parser("serve", help="Iniciar backend y página existente.")
    serve.add_argument("--host", default=None)
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--cert", type=Path)
    serve.add_argument("--key", type=Path)
    commands.add_parser("backup", help="Crear copia SQLite y documentos copiados.")
    commands.add_parser("check", help="Comprobar integridad y concordancia de stock con movimientos.")
    restore_parser = commands.add_parser("restore", help="Restaurar en una carpeta nueva.")
    restore_parser.add_argument("archive", type=Path)
    restore_parser.add_argument("destination", type=Path)
    args = parser.parse_args(argv)
    settings = Settings.from_env(args.data_dir)
    try:
        if args.command == "restore":
            result = {"database": str(restore(args.archive, args.destination))}
        elif args.command == "serve":
            args.host = args.host or configured_host(settings)
            saved = read_network(settings.data_dir)
            if args.host not in {"127.0.0.1", "localhost", "::1"} and not (
                settings.password or (saved["enabled"] and saved["password_hash"])
            ):
                parser.error("Define PROJECTBENCH_PASSWORD antes de activar acceso desde la red local.")
            settings.bind_host, settings.port, settings.tls = args.host, args.port, bool(args.cert)
            if bool(args.cert) != bool(args.key):
                parser.error("--cert y --key se necesitan juntos.")
            import uvicorn

            from .api import create_app

            uvicorn.run(
                create_app(settings),
                host=args.host,
                port=args.port,
                proxy_headers=False,
                ssl_certfile=str(args.cert) if args.cert else None,
                ssl_keyfile=str(args.key) if args.key else None,
            )
            return 0
        else:
            store = Store(settings.data_dir)
            if args.command == "check":
                result = store.integrity()
            elif args.command == "backup":
                result = Backups(store).create()
            else:
                result = {"database": str(store.db.path), "schema_version": 1}
                if args.register_self:
                    existing = store.projects(q=str(args.register_self.resolve()))["items"]
                    if not any(
                        p["root_path"].casefold() == str(args.register_self.resolve()).casefold()
                        for p in existing
                    ):
                        result["project"] = store.create_project(
                            ProjectCreate(name="ProjectBench", root_path=str(args.register_self.resolve()))
                        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result.get("ok", True) else 1
    except (DomainError, OSError, ValueError) as exc:
        parser.exit(1, str(exc) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
