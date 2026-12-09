import base64
import json
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from projectbench.api import create_app
from projectbench.config import Settings
from projectbench.network import NetworkAccess, configured_host, read_network


def basic(password):
    return {"Authorization": "Basic " + base64.b64encode(("taller:" + password).encode()).decode()}


def local_app(tmp_path):
    settings = Settings(tmp_path / "data", allowed_hosts=("testserver", "127.0.0.1"), port=8765, managed=True)
    return settings, create_app(settings)


def save(client, body):
    preview = client.post("/api/v1/network/preview", json=body)
    assert preview.status_code == 200, preview.text
    result = client.put(
        "/api/v1/network", json=body, headers={"X-Confirmation-Token": preview.json()["confirmation_token"]}
    )
    assert result.status_code == 200, result.text
    return preview.json(), result.json()


def test_local_configuration_is_confirmed_and_remote_requires_saved_credentials(tmp_path):
    settings, app = local_app(tmp_path)
    password = "only-for-network-test-123"
    with TestClient(app, client=("127.0.0.1", 40000)) as local:
        assert local.get("/api/v1/network").json()["can_manage"]
        remote = TestClient(app, client=("192.168.1.25", 40000))
        assert remote.get("/api/v1/health").status_code == 403
        body = {"expected_revision": 0, "enabled": True, "username": "taller", "password": password}
        assert local.put("/api/v1/network", json=body).status_code == 409
        preview, result = save(local, body)
        assert password not in json.dumps(preview) and result["restart_required"]
        assert configured_host(settings) == "0.0.0.0"
        raw = (settings.data_dir / "network.json").read_text()
        assert password not in raw and "pbkdf2_sha256" in raw
        assert remote.get("/api/v1/health").status_code == 401
        assert remote.get("/api/v1/health", headers=basic(password)).status_code == 200
        assert not remote.get("/api/v1/network", headers=basic(password)).json()["can_manage"]
        assert remote.post("/api/v1/network/preview", json=body, headers=basic(password)).status_code == 403
        assert (
            remote.get("/api/v1/health", headers={**basic(password), "Host": "ProjectBench.lan"}).status_code
            == 200
        )
        internet = TestClient(app, client=("203.0.113.8", 40000))
        assert internet.get("/api/v1/health", headers=basic(password)).status_code == 403
        save(local, {"expected_revision": 1, "enabled": False, "username": "taller"})
        assert configured_host(settings) == "127.0.0.1"
        assert remote.get("/api/v1/health", headers=basic(password)).status_code == 403
        assert local.get("/api/v1/health").status_code == 200


def test_qr_contains_selected_url_only_and_addresses_follow_dhcp(tmp_path):
    _, app = local_app(tmp_path)
    addresses = [{"address": "192.168.1.31", "adapter": "Ethernet"}]
    with (
        patch("projectbench.network.lan_addresses", return_value=addresses),
        TestClient(app, client=("127.0.0.1", 40000)) as local,
    ):
        state = local.get("/api/v1/network").json()
        assert state["preferred_url"] == "http://ProjectBench.lan:8765/" and not state["active"]
        import qrcode

        with patch("projectbench.network.qrcode.make", wraps=qrcode.make) as make:
            image = local.get("/api/v1/network/qr.svg?target=lan")
            assert image.status_code == 200 and b"<svg" in image.content
            assert make.call_args.args[0] == state["preferred_url"]
            assert local.get("/api/v1/network/qr.svg?target=ipv4&address=192.168.1.31").status_code == 200
            assert make.call_args.args[0] == "http://192.168.1.31:8765/"
        addresses[0] = {"address": "192.168.1.41", "adapter": "Ethernet"}
        app.state.network.addresses(refresh=True)
        assert local.get("/api/v1/network").json()["addresses"][0]["address"] == "192.168.1.41"
        assert local.get("/api/v1/network/qr.svg?target=ipv4&address=192.168.1.31").status_code == 409
        assert local.get("/api/v1/network/qr.svg?target=other").status_code == 422
        assert local.get("/api/v1/network").json()["stable_url"] == state["stable_url"]
        assert local.get("/api/v1/health", headers={"Host": "foreign.invalid"}).status_code == 400


def test_password_rotation_revision_and_active_task_guard(tmp_path):
    settings, app = local_app(tmp_path)
    with TestClient(app, client=("127.0.0.1", 40000)) as local:
        missing = {"expected_revision": 0, "enabled": True, "username": "taller"}
        assert local.post("/api/v1/network/preview", json=missing).status_code == 400
        first = {**missing, "password": "first-password-123"}
        preview = local.post("/api/v1/network/preview", json=first).json()
        assert (
            local.put(
                "/api/v1/network",
                json={**first, "password": "different-password-123"},
                headers={"X-Confirmation-Token": preview["confirmation_token"]},
            ).status_code
            == 409
        )
        app.state.project_tools.active["test-task"] = {}
        assert local.post("/api/v1/network/preview", json=first).status_code == 409
        app.state.project_tools.active.clear()
        save(local, first)
        assert app.state.network.authenticate(basic(first["password"])["Authorization"])
        save(local, {**first, "expected_revision": 1, "password": "replacement-password-123"})
        assert not app.state.network.authenticate(basic(first["password"])["Authorization"])
        assert app.state.network.authenticate(basic("replacement-password-123")["Authorization"])
        assert local.post("/api/v1/network/preview", json=first).status_code == 409
        public = local.get("/api/v1/network").text
        assert "password_hash" not in public and "replacement-password" not in public
        assert read_network(settings.data_dir)["revision"] == 2


def test_mdns_keeps_hostname_while_republishing_changed_addresses(store):
    settings = Settings(store.db.data_dir, bind_host="0.0.0.0")
    manager = NetworkAccess(settings, store)
    manager.store_tools = SimpleNamespace(active={})
    calls = []

    class Stop:
        count = 0

        def is_set(self):
            return False

        def wait(self, seconds):
            self.count += 1
            return self.count == 2

    class Publisher:
        def __init__(self, **kwargs):
            pass

        def register_service(self, info):
            calls.append((info.server, info.parsed_addresses()))

        def unregister_service(self, info):
            pass

        def close(self):
            pass

    manager.stopped = Stop()
    with (
        patch.object(
            manager, "addresses", side_effect=[[{"address": "192.168.1.31"}], [{"address": "192.168.1.41"}]]
        ),
        patch("projectbench.network.Zeroconf", Publisher),
    ):
        manager._announce()
    assert calls == [(manager.hostname + ".", ["192.168.1.31"]), (manager.hostname + ".", ["192.168.1.41"])]
    assert NetworkAccess(settings, store).hostname == manager.hostname
