import os
import socket
from dataclasses import dataclass
from pathlib import Path


def default_data_dir():
    base = os.environ.get("LOCALAPPDATA")
    return Path(
        os.environ.get("PROJECTBENCH_DATA_DIR")
        or (str(Path(base) / "ProjectBench/data") if base else str(Path.cwd() / "runtime"))
    ).resolve()


@dataclass
class Settings:
    data_dir: Path
    username: str = "taller"
    password: str = ""
    allowed_hosts: tuple[str, ...] = ()
    bind_host: str = "127.0.0.1"
    port: int = 8765
    managed: bool = False
    tls: bool = False

    @classmethod
    def from_env(cls, data_dir=None):
        hosts = {"localhost", "127.0.0.1", "::1", socket.gethostname(), socket.getfqdn()}
        try:
            hosts.update(row[4][0] for row in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET))
        except OSError:
            pass
        hosts.update(filter(None, os.environ.get("PROJECTBENCH_ALLOWED_HOSTS", "").split(",")))
        return cls(
            Path(data_dir) if data_dir else default_data_dir(),
            os.environ.get("PROJECTBENCH_USERNAME", "taller"),
            os.environ.get("PROJECTBENCH_PASSWORD", ""),
            tuple(hosts),
        )
