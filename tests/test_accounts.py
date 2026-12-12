import base64
import json
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from projectbench.accounts import ACTIONS, COOKIE, route_action
from projectbench.api import create_app
from projectbench.config import Settings

PASSWORD = "account-test-password-123"


def create(client, name="admin", level=0):
    response = client.post(
        "/api/v1/accounts",
        json={"username": name, "nickname": "Nickname", "password": PASSWORD, "level_access": level},
    )
    assert response.status_code == 201, response.text
    assert "password" not in response.text
    return response.json()


def login(client, name="admin"):
    response = client.post("/api/v1/auth/login", json={"username": name, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return response


def local_app(tmp_path):
    return create_app(
        Settings(tmp_path / "data", allowed_hosts=("testserver",), password="legacy-network-pass")
    )


def test_accounts_sessions_profile_and_audit(tmp_path):
    app = local_app(tmp_path)
    with TestClient(app, client=("127.0.0.1", 1)) as owner:
        admin = create(owner)
        assert (
            owner.post(
                "/api/v1/accounts", json={"username": "ADMIN", "nickname": "Other", "password": PASSWORD}
            ).status_code
            == 409
        )
        user = TestClient(app, client=("192.168.1.5", 1))
        assert user.get("/").status_code == 200
        assert user.get("/api/v1/projects").status_code == 401
        response = login(user)
        assert (
            "HttpOnly" in response.headers["set-cookie"]
            and "SameSite=strict" in response.headers["set-cookie"]
        )
        state = user.get("/api/v1/auth/session").json()
        assert state["user"]["id"] == admin["id"] and state["capabilities"] == list(ACTIONS)
        assert (
            user.patch("/api/v1/auth/profile", json={"expected_revision": 1, "level_access": 0}).status_code
            == 422
        )
        profile = user.patch("/api/v1/auth/profile", json={"expected_revision": 1, "nickname": "Nuevo"})
        assert profile.status_code == 200 and profile.json()["id"] == admin["id"]
        assert (
            user.patch("/api/v1/auth/profile", json={"expected_revision": 1, "nickname": "Stale"}).status_code
            == 409
        )
        assert (
            user.patch(
                "/api/v1/auth/profile", json={"expected_revision": 2, "password": "a-secret-too-short"}
            ).status_code
            == 401
        )
        assert user.get("/api/v1/auth/devices").status_code == 200
        assert any(
            e["payload"].get("actor_user_id") == admin["id"] for e in owner.get("/api/v1/events").json()
        )
        raw = json.dumps(owner.get("/api/v1/events").json())
        assert PASSWORD not in raw and "pbkdf2" not in raw
        assert user.post("/api/v1/auth/logout").status_code == 200
        assert user.get("/api/v1/projects").status_code == 401


def test_live_levels_api_denials_last_admin_and_revocation(tmp_path):
    app = local_app(tmp_path)
    with TestClient(app, client=("127.0.0.1", 1)) as owner:
        admin = create(owner)
        assert (
            owner.post("/api/v1/permissions/levels", json={"level": 10, "name": "Consulta"}).status_code
            == 201
        )
        limited = create(owner, "reader", 10)
        assert owner.put("/api/v1/permissions/actions/project.read", json={"level": 10}).status_code == 200
        reader = TestClient(app, client=("192.168.1.5", 1))
        login(reader, "reader")
        assert reader.get("/api/v1/projects").status_code == 200
        for method, path, body in [
            ("post", "/api/v1/projects", {"name": "denied"}),
            ("get", "/api/v1/accounts", None),
            ("put", "/api/v1/permissions/actions/account.manage", {"level": 10}),
            ("get", "/api/v1/backups/anything/file", None),
            ("get", "/api/v1/exports/catalog.json", None),
        ]:
            response = getattr(reader, method)(path, **({"json": body} if body is not None else {}))
            assert response.status_code == 403, (path, response.text)
        assert owner.put("/api/v1/permissions/actions/project.read", json={"level": 0}).status_code == 200
        assert reader.get("/api/v1/projects").status_code == 403
        assert (
            owner.patch(
                "/api/v1/accounts/" + admin["id"], json={"expected_revision": 1, "active": False}
            ).status_code
            == 409
        )
        pair = reader.post("/api/v1/auth/pair").json()
        assert (
            owner.patch(
                "/api/v1/accounts/" + limited["id"], json={"expected_revision": 1, "active": False}
            ).status_code
            == 200
        )
        assert reader.get("/api/v1/projects").status_code == 401
        token = pair["url"].split("#vincular/")[1]
        assert owner.post("/api/v1/auth/redeem", json={"token": token}).status_code == 401
        assert reader.get("/api/v1/auth/session").json()["authenticated"] is False


def test_pairing_atomic_one_use_and_device_ownership(tmp_path):
    app = local_app(tmp_path)
    with TestClient(app, client=("127.0.0.1", 1)) as owner:
        create(owner)
        create(owner, "other")
        source = TestClient(app, client=("192.168.1.5", 1))
        login(source)
        pair = source.post("/api/v1/auth/pair").json()
        assert "<svg" in base64.b64decode(pair["qr_base64"]).decode()
        token = pair["url"].split("#vincular/")[1]
        assert PASSWORD not in pair["url"]

        def redeem(_):
            browser = TestClient(app, client=("192.168.1.6", 1))
            return browser.post("/api/v1/auth/redeem", json={"token": token}).status_code

        with ThreadPoolExecutor(2) as pool:
            assert sorted(pool.map(redeem, range(2))) == [200, 401]
        other = TestClient(app, client=("192.168.1.7", 1))
        login(other, "other")
        source_session = source.get("/api/v1/auth/session").json()["user"]["session_id"]
        other.delete("/api/v1/auth/devices/" + source_session)
        assert source.get("/api/v1/auth/profile").status_code == 200
        source.delete("/api/v1/auth/devices/" + source_session)
        assert source.get("/api/v1/auth/profile").status_code == 401


def test_password_rotation_expiry_origin_and_no_credential_echo(tmp_path):
    app = local_app(tmp_path)
    with TestClient(app, client=("127.0.0.1", 1)) as owner:
        admin = create(owner)
        user = TestClient(app, client=("192.168.1.5", 1))
        login(user)
        assert (
            user.post("/api/v1/auth/pair", headers={"Origin": "https://foreign.invalid"}).status_code == 403
        )
        password = "x" * 257
        response = user.post("/api/v1/auth/login", json={"username": "admin", "password": password})
        assert response.status_code == 422 and password not in response.text
        assert (
            user.patch(
                "/api/v1/auth/profile",
                json={
                    "expected_revision": 1,
                    "password": "new-password-123456",
                    "current_password": PASSWORD,
                },
            ).status_code
            == 200
        )
        assert user.get("/api/v1/projects").status_code == 401
        assert owner.get("/api/v1/auth/session").json()["trusted_local"]
        # Revoked cookies cannot fall back to the trusted local owner context.
        owner.cookies.set(COOKIE, user.cookies.get(COOKIE))
        assert owner.get("/api/v1/accounts").status_code == 401
        owner.cookies.clear()
        assert owner.get("/api/v1/accounts").status_code == 200
        assert owner.get("/api/v1/accounts").json()[0]["id"] == admin["id"]
        wrong = TestClient(app, client=("192.168.1.9", 1))
        for _ in range(10):
            assert (
                wrong.post(
                    "/api/v1/auth/login", json={"username": "missing", "password": "wrong"}
                ).status_code
                == 401
            )
        assert (
            wrong.post("/api/v1/auth/login", json={"username": "missing", "password": "wrong"}).status_code
            == 429
        )


def test_every_existing_api_route_has_a_policy():
    app = create_app(Settings(__import__("pathlib").Path("unused")))
    for route in app.routes:
        if route.path.startswith("/api/") and not route.path.startswith("/api/v1/auth/"):
            for method in route.methods:
                assert route_action(route, method) in ACTIONS, (route.path, method)


def test_level_lifecycle_expired_pairings_and_sessions(tmp_path):
    app = local_app(tmp_path)
    with TestClient(app, client=("127.0.0.1", 1)) as owner:
        assert (
            owner.post("/api/v1/permissions/levels", json={"level": 2, "name": "Auxiliar"}).status_code == 201
        )
        assert (
            owner.post(
                "/api/v1/accounts",
                json={"username": "first", "nickname": "Primero", "password": PASSWORD, "level_access": 2},
            ).status_code
            == 400
        )
        create(owner)
        assert (
            owner.put("/api/v1/permissions/levels/2", json={"level": 2, "name": "Consulta"}).status_code
            == 200
        )
        assert (
            owner.put("/api/v1/permissions/levels/0", json={"level": 0, "name": "Alterado"}).status_code
            == 400
        )
        assert owner.delete("/api/v1/permissions/levels/0").status_code == 400
        assert owner.delete("/api/v1/permissions/levels/2").status_code == 200
        user = TestClient(app, client=("192.168.1.5", 1))
        login(user)
        pair = user.post("/api/v1/auth/pair").json()
        token = pair["url"].split("#vincular/")[1]
        with app.state.store.db.transaction() as c:
            c.execute("UPDATE account_pairings SET expires=0")
        assert owner.post("/api/v1/auth/redeem", json={"token": token}).status_code == 401
        with app.state.store.db.transaction() as c:
            c.execute("UPDATE user_sessions SET expires=0")
        assert user.get("/api/v1/projects").status_code == 401
        assert (
            owner.post("/api/v1/permissions/levels", json={"level": 2, "name": "Consulta"}).status_code == 201
        )
        create(owner, "restricted", 2)
        assert owner.delete("/api/v1/permissions/levels/2").status_code == 409


def test_authorization_rechecked_after_preview_and_password_hash_only(tmp_path):
    app = local_app(tmp_path)
    with TestClient(app, client=("127.0.0.1", 1)) as owner:
        admin = create(owner)
        user = TestClient(app, client=("192.168.1.5", 1))
        login(user)
        # Even a complete account cannot use a caller-supplied actor identity.
        assert (
            user.post(
                "/api/v1/accounts",
                json={"username": "bad", "nickname": "Bad", "password": PASSWORD, "actor_user_id": "spoof"},
            ).status_code
            == 422
        )
        assert (
            owner.post("/api/v1/permissions/levels", json={"level": 1, "name": "Limitado"}).status_code == 201
        )
        create(owner, "second", 1)
        assert owner.put("/api/v1/permissions/actions/project.update", json={"level": 1}).status_code == 200
        second = TestClient(app, client=("192.168.1.6", 1))
        login(second, "second")
        assert second.post("/api/v1/projects/discover", json={"root_path": str(tmp_path)}).status_code != 403
        owner.put("/api/v1/permissions/actions/project.update", json={"level": 0})
        assert second.post("/api/v1/projects/discover", json={"root_path": str(tmp_path)}).status_code == 403
        with app.state.store.db.transaction(False) as c:
            row = c.execute("SELECT password_hash FROM users WHERE id=?", (admin["id"],)).fetchone()
            assert PASSWORD not in row[0] and row[0].startswith("pbkdf2_sha256$")
            tokens = [r[0] for r in c.execute("SELECT token_hash FROM user_sessions")]
            assert user.cookies.get(COOKIE) not in tokens


def test_unclassified_routes_fail_closed_including_auth_namespace(tmp_path):
    app = local_app(tmp_path)

    @app.get("/api/v1/unclassified")
    def unclassified():
        return {"must_not_be_exposed": True}

    @app.get("/api/v1/auth/unclassified")
    def unclassified_auth():
        return {"must_not_be_exposed": True}

    with TestClient(app, client=("127.0.0.1", 1)) as owner:
        assert owner.get("/api/v1/unclassified").status_code == 403
        assert owner.get("/api/v1/auth/unclassified").status_code == 403


def test_legacy_basic_can_be_retired_without_breaking_personal_sessions(tmp_path):
    app = local_app(tmp_path)
    with TestClient(app, client=("127.0.0.1", 1)) as owner:
        assert owner.put("/api/v1/permissions/legacy", json={"enabled": False}).status_code == 409
        create(owner)
        personal = TestClient(app, client=("192.168.1.5", 1))
        login(personal)
        shared = TestClient(app, client=("192.168.1.6", 1))
        header = {"Authorization": "Basic " + base64.b64encode(b"taller:legacy-network-pass").decode()}
        assert shared.get("/api/v1/projects", headers=header).status_code == 200
        assert owner.put("/api/v1/permissions/legacy", json={"enabled": False}).status_code == 200
        assert shared.get("/api/v1/projects", headers=header).status_code == 401
        assert personal.get("/api/v1/projects").status_code == 200
        assert owner.get("/api/v1/permissions").json()["legacy_basic"] is False
        assert owner.get("/api/v1/accounts").status_code == 200
