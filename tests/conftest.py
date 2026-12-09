import base64
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from projectbench.api import create_app
from projectbench.config import Settings
from projectbench.store import Store


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


@pytest.fixture
def project_root(tmp_path):
    path = tmp_path / "workshop-project"
    path.mkdir()
    return path


@pytest.fixture
def client(tmp_path):
    settings = Settings(
        Path(tmp_path) / "api-data", password="test-only-password", allowed_hosts=("testserver",)
    )
    auth = "Basic " + base64.b64encode(b"taller:test-only-password").decode()
    with TestClient(create_app(settings), headers={"Authorization": auth}) as instance:
        yield instance
