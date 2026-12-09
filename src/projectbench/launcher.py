"""Arranque local del servidor y apertura del cliente web cuando este disponible."""

from __future__ import annotations

import argparse
import json
import socket
import threading
import time
import webbrowser
from http.client import HTTPException
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

from .cli import main as cli_main


def ready(url):
    # La comprobacion local no debe pasar por un proxy configurado en Windows.
    opener = build_opener(ProxyHandler({}))
    try:
        with opener.open(url + "api/v1/health", timeout=1) as response:
            health = json.loads(response.read(65536))
        if not (
            isinstance(health, dict)
            and health.get("ok") is True
            and isinstance(health.get("application_version"), str)
            and isinstance(health.get("schema_version"), int)
        ):
            return False
        with opener.open(url, timeout=1) as response:
            return b"ProjectBench" in response.read(65536)
    except (OSError, URLError, ValueError, HTTPException):
        return False


def open_browser_when_ready(url):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if ready(url):
            try:
                opened = webbrowser.open(url)
            except webbrowser.Error:
                opened = False
            if not opened:
                print(f"Abre la interfaz manualmente: {url}", flush=True)
            return
        time.sleep(0.25)
    print(f"No se ha podido abrir la web automaticamente. Consulta el servidor y abre {url}", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Iniciar ProjectBench y abrir su interfaz web.")
    parser.add_argument("--port", type=int, default=8765, help="Puerto del servidor (8765 por defecto).")
    parser.add_argument("--host", choices=("127.0.0.1", "localhost", "0.0.0.0", "::1"), default=None)
    parser.add_argument("--data-dir", type=Path, help="Directorio de datos alternativo.")
    parser.add_argument("--no-browser", action="store_true", help="Arrancar sin abrir el navegador.")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("El puerto debe estar entre 1 y 65535.")
    local_host = "::1" if args.host == "::1" else "127.0.0.1"
    url_host = "[::1]" if local_host == "::1" else local_host
    url = f"http://{url_host}:{args.port}/"

    if ready(url):
        print(f"ProjectBench ya esta iniciado: {url}", flush=True)
        if not args.no_browser:
            open_browser_when_ready(url)
        return 0

    family = socket.AF_INET6 if local_host == "::1" else socket.AF_INET
    with socket.socket(family, socket.SOCK_STREAM) as probe:
        probe.settimeout(1)
        if probe.connect_ex((local_host, args.port)) == 0:
            parser.error(f"El puerto {args.port} esta ocupado por otro servicio. Usa --port OTRO_PUERTO.")

    print(f"Iniciando ProjectBench: {url}", flush=True)
    print("Manten esta ventana abierta. Pulsa Ctrl+C para detener el servidor.", flush=True)
    if not args.no_browser:
        threading.Thread(target=open_browser_when_ready, args=(url,), daemon=True).start()
    command = ["--data-dir", str(args.data_dir)] if args.data_dir else []
    host_args = ["--host", args.host] if args.host else []
    return cli_main([*command, "serve", *host_args, "--port", str(args.port)])


if __name__ == "__main__":
    raise SystemExit(main())
