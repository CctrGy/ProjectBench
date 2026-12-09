"""Backend sin ventanas, con registro y recuperacion de errores para Windows."""

from __future__ import annotations

import argparse
import contextlib
import logging
import logging.handlers
import os
import threading
from pathlib import Path

import uvicorn

from .api import create_app
from .config import Settings
from .launcher import ready
from .network import configured_host


@contextlib.contextmanager
def instance_lock(path):
    import msvcrt

    with path.open("a+b") as stream:
        if stream.seek(0, os.SEEK_END) == 0:
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            yield False
            return
        try:
            yield True
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def configure_logging(directory):
    directory.mkdir(parents=True, exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(
        directory / "backend.log", maxBytes=2 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logger = logging.getLogger(name)
        logger.handlers.clear()
        logger.propagate = True


def run_server(settings, port, stop_file):
    server = uvicorn.Server(
        uvicorn.Config(
            create_app(settings),
            host=settings.bind_host,
            port=port,
            proxy_headers=False,
            log_config=None,
            access_log=False,
        )
    )
    finished = threading.Event()

    def watch_stop():
        while not finished.wait(0.5):
            if stop_file.exists():
                server.should_exit = True
                return
            if configured_host(settings) != settings.bind_host:
                server.should_exit = True
                return

    watcher = threading.Thread(target=watch_stop, daemon=True)
    watcher.start()
    try:
        server.run()
    finally:
        finished.set()
        watcher.join(timeout=2)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Backend permanente de ProjectBench, sin navegador.")
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("Puerto fuera de rango.")
    settings = Settings.from_env(args.data_dir)
    settings.data_dir = settings.data_dir.resolve()
    configure_logging(settings.data_dir / "logs")
    log = logging.getLogger("projectbench.background")
    stop_file = settings.data_dir / "backend.stop"
    url = f"http://127.0.0.1:{args.port}/"
    with instance_lock(settings.data_dir / "backend.lock") as acquired:
        if not acquired:
            log.info("Ya existe un supervisor para este directorio de datos.")
            return 0
        log.info("Supervisor iniciado. PID=%s URL=%s", os.getpid(), url)
        waiting = False
        while not stop_file.exists():
            settings = Settings.from_env(args.data_dir)
            settings.bind_host = configured_host(settings)
            settings.port, settings.managed = args.port, True
            if ready(url):
                if not waiting:
                    log.info("Se supervisa el backend que ya esta activo en %s", url)
                waiting = True
            else:
                waiting = False
                try:
                    log.info("Iniciando backend en %s", url)
                    run_server(settings, args.port, stop_file)
                except (Exception, SystemExit):
                    log.exception("El backend fallo; se reintentara en cinco segundos.")
                if not stop_file.exists():
                    log.warning("El backend se detuvo; se reiniciara en cinco segundos.")
            for _ in range(10):
                if stop_file.exists():
                    break
                threading.Event().wait(0.5)
        log.info("Backend detenido por solicitud del usuario.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
