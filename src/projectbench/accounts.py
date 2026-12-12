"""Local accounts, revocable browser sessions and a single authorization policy."""

from __future__ import annotations

import hashlib
import secrets
import time
import uuid
from contextvars import ContextVar

from starlette.routing import Match

from .errors import require
from .network import hash_password, verify_password

actor = ContextVar("projectbench_actor", default=None)
COOKIE = "projectbench_session"
SESSION_SECONDS = 30 * 24 * 3600
ACTIONS = {
    "system.read": "Estado y resumen",
    "project.read": "Consultar proyectos y documentos",
    "project.update": "Modificar proyectos y documentos",
    "inventory.read": "Consultar inventario",
    "inventory.update": "Editar catálogo y ubicaciones",
    "inventory.move": "Registrar movimientos",
    "tool.execute": "Configurar y ejecutar herramientas",
    "account.manage": "Administrar cuentas",
    "permission.manage": "Administrar niveles y requisitos",
    "settings.read": "Consultar configuración",
    "settings.manage": "Modificar configuración",
    "backup.manage": "Crear y descargar copias",
    "exchange.manage": "Importar y exportar datos",
    "activity.read": "Consultar auditoría",
}
TAG_ACTIONS = {
    "Sistema": ("system.read", "system.read"),
    "Proyectos": ("project.read", "project.update"),
    "Partes": ("project.read", "project.update"),
    "Versiones": ("project.read", "project.update"),
    "Web pública": ("project.read", "project.update"),
    "Metadatos de proyecto": ("project.read", "project.update"),
    "Estructura de proyecto": ("project.read", "project.update"),
    "Estabilidad local": ("project.read", "project.update"),
    "Herramientas de proyecto": ("project.read", "tool.execute"),
    "Materiales": ("inventory.read", "project.update"),
    "Inventario": ("inventory.read", "inventory.update"),
    "Ubicaciones": ("inventory.read", "inventory.update"),
    "Existencias": ("inventory.read", "inventory.update"),
    "Movimientos": ("inventory.read", "inventory.move"),
    "Documentos": ("project.read", "project.update"),
    "Copias": ("backup.manage", "backup.manage"),
    "Historial": ("activity.read", "activity.read"),
    "Configuración": ("settings.read", "settings.manage"),
    "Intercambio": ("exchange.manage", "exchange.manage"),
    "Vinculación": ("settings.read", "settings.manage"),
    "Cuentas": ("account.manage", "account.manage"),
    "Permisos": ("permission.manage", "permission.manage"),
}


def route_action(route, method):
    if route.path.startswith("/api/prototype/"):
        return "system.read" if route.path.endswith(("health", "hello")) else "project.update"
    if not route.path.startswith("/api/"):
        return "system.read"
    for tag in getattr(route, "tags", []):
        if tag in TAG_ACTIONS:
            return TAG_ACTIONS[tag][0 if method in {"GET", "HEAD", "OPTIONS"} else 1]
    return None


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def public_user(row):
    return {key: row[key] for key in ("id", "username", "nickname", "level_access", "active", "revision")}


class Accounts:
    def __init__(self, store):
        self.store = store
        with store.db.transaction() as c:
            for sql in [
                "CREATE TABLE IF NOT EXISTS access_levels(level INTEGER PRIMARY KEY CHECK(level BETWEEN 0 AND 255),name TEXT NOT NULL)",
                "CREATE TABLE IF NOT EXISTS action_permissions(action TEXT PRIMARY KEY,level INTEGER NOT NULL REFERENCES access_levels(level))",
                "CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,username TEXT NOT NULL COLLATE NOCASE UNIQUE,nickname TEXT NOT NULL,password_hash TEXT NOT NULL,level_access INTEGER NOT NULL REFERENCES access_levels(level),active INTEGER NOT NULL DEFAULT 1,revision INTEGER NOT NULL DEFAULT 1)",
                "CREATE TABLE IF NOT EXISTS user_sessions(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),token_hash TEXT NOT NULL UNIQUE,label TEXT NOT NULL,expires REAL NOT NULL,created REAL NOT NULL)",
                "CREATE TABLE IF NOT EXISTS account_pairings(token_hash TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),expires REAL NOT NULL)",
                "CREATE TABLE IF NOT EXISTS login_attempts(key TEXT PRIMARY KEY,attempts INTEGER NOT NULL,expires REAL NOT NULL)",
            ]:
                c.execute(sql + " STRICT")
            c.execute("INSERT OR IGNORE INTO access_levels VALUES(0,'Acceso completo')")
            c.executemany("INSERT OR IGNORE INTO action_permissions VALUES(?,0)", [(a,) for a in ACTIONS])
        self.dummy_hash = hash_password(secrets.token_urlsafe(32))

    def audit(self, c, action, key, payload):
        self.store.event(c, action, "account", key, payload)

    def users(self):
        with self.store.db.transaction(False) as c:
            return [public_user(r) for r in c.execute("SELECT * FROM users ORDER BY username")]

    def create(self, data):
        hashed = hash_password(data.password.get_secret_value())
        key = str(uuid.uuid4())
        with self.store.write() as c:
            require(
                data.level_access == 0
                or c.execute("SELECT 1 FROM users WHERE active=1 AND level_access=0").fetchone(),
                "first_administrator",
                "La primera cuenta debe tener nivel 0.",
            )
            require(
                c.execute("SELECT count(*) FROM users").fetchone()[0] < 500,
                "account_limit",
                "Se ha alcanzado el límite de cuentas.",
            )
            require(
                c.execute("SELECT 1 FROM access_levels WHERE level=?", (data.level_access,)).fetchone(),
                "invalid_level",
                "El nivel no existe.",
            )
            c.execute(
                "INSERT INTO users VALUES(?,?,?,?,?,1,1)",
                (key, data.username, data.nickname, hashed, data.level_access),
            )
            self.audit(
                c, "account.created", key, {"username": data.username, "level_access": data.level_access}
            )
            return public_user(c.execute("SELECT * FROM users WHERE id=?", (key,)).fetchone())

    def update(self, key, data, own=False):
        changes = data.model_dump(exclude_unset=True)
        revision = changes.pop("expected_revision")
        current_password = changes.pop("current_password", None)
        password = changes.pop("password", None)
        hashed = hash_password(password.get_secret_value()) if password else None
        with self.store.write() as c:
            old = c.execute("SELECT * FROM users WHERE id=?", (key,)).fetchone()
            require(old is not None, "not_found", "Cuenta no encontrada.", 404)
            require(
                old["revision"] == revision,
                "revision_conflict",
                "La cuenta ha cambiado. Recarga sus datos.",
                409,
            )
            if own and password:
                require(
                    current_password
                    and verify_password(current_password.get_secret_value(), old["password_hash"]),
                    "invalid_credentials",
                    "La contraseña actual no es correcta.",
                    401,
                )
            if "level_access" in changes:
                require(
                    c.execute(
                        "SELECT 1 FROM access_levels WHERE level=?", (changes["level_access"],)
                    ).fetchone(),
                    "invalid_level",
                    "El nivel no existe.",
                )
            if (
                old["active"]
                and old["level_access"] == 0
                and (changes.get("active") is False or changes.get("level_access", 0) != 0)
            ):
                require(
                    c.execute("SELECT count(*) FROM users WHERE active=1 AND level_access=0").fetchone()[0]
                    > 1,
                    "last_administrator",
                    "Debe conservarse al menos una cuenta activa con nivel 0.",
                    409,
                )
            if hashed:
                changes["password_hash"] = hashed
            if changes:
                c.execute(
                    "UPDATE users SET "
                    + ",".join(k + "=?" for k in changes)
                    + ",revision=revision+1 WHERE id=?",
                    (*changes.values(), key),
                )
            if password or changes.get("active") is False or "level_access" in changes:
                c.execute("DELETE FROM user_sessions WHERE user_id=?", (key,))
                c.execute("DELETE FROM account_pairings WHERE user_id=?", (key,))
            self.audit(
                c,
                "account.updated",
                key,
                {"fields": [k for k in changes if k != "password_hash"], "password_changed": bool(password)},
            )
            return public_user(c.execute("SELECT * FROM users WHERE id=?", (key,)).fetchone())

    def authenticate(self, username, password, client):
        key = digest(client)
        with self.store.db.transaction() as c:
            attempt = c.execute("SELECT * FROM login_attempts WHERE key=?", (key,)).fetchone()
            require(
                not attempt or attempt["expires"] < time.time() or attempt["attempts"] < 10,
                "login_throttled",
                "Demasiados intentos. Espera un minuto.",
                429,
            )
            row = c.execute("SELECT * FROM users WHERE username=? COLLATE NOCASE", (username,)).fetchone()
            valid = verify_password(password, row["password_hash"] if row else self.dummy_hash)
            if row and row["active"] and valid:
                c.execute("DELETE FROM login_attempts WHERE key=?", (key,))
                return public_user(row)
            count = attempt["attempts"] + 1 if attempt and attempt["expires"] > time.time() else 1
            c.execute(
                "INSERT INTO login_attempts VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET attempts=excluded.attempts,expires=excluded.expires",
                (key, count, time.time() + 60),
            )
        require(False, "invalid_credentials", "Usuario o contraseña incorrectos.", 401)

    def session(self, token):
        if not token or len(token) > 256:
            return None
        with self.store.db.transaction(False) as c:
            row = c.execute(
                "SELECT u.*,s.id AS session_id FROM user_sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires>? AND u.active=1",
                (digest(token), time.time()),
            ).fetchone()
            return {**public_user(row), "session_id": row["session_id"]} if row else None

    def issue_session(self, c, user_id, label):
        token, key = secrets.token_urlsafe(32), str(uuid.uuid4())
        c.execute("DELETE FROM user_sessions WHERE expires<?", (time.time(),))
        c.execute("DELETE FROM account_pairings WHERE expires<?", (time.time(),))
        require(
            c.execute("SELECT count(*) FROM user_sessions WHERE user_id=?", (user_id,)).fetchone()[0] < 50,
            "session_limit",
            "Revoca un dispositivo antes de vincular otro.",
            409,
        )
        c.execute(
            "INSERT INTO user_sessions VALUES(?,?,?,?,?,?)",
            (key, user_id, digest(token), label, time.time() + SESSION_SECONDS, time.time()),
        )
        self.audit(c, "session.created", user_id, {"session_id": key})
        return token

    def login(self, data, client):
        user = self.authenticate(data.username, data.password.get_secret_value(), client)
        with self.store.write() as c:
            # Recheck after password verification, before issuing a session.
            row = c.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone()
            require(
                row["active"] and row["revision"] == user["revision"],
                "account_changed",
                "La cuenta ha cambiado. Repite el acceso.",
                409,
            )
            return self.issue_session(c, user["id"], data.label)

    def capabilities(self, user, trusted=False):
        if trusted:
            return list(ACTIONS)
        if not user:
            return []
        with self.store.db.transaction(False) as c:
            return [
                r["action"]
                for r in c.execute(
                    "SELECT action FROM action_permissions WHERE level>=?", (user["level_access"],)
                )
                if r["action"] in ACTIONS
            ]

    def authorize(self, request):
        for route in request.app.routes:
            match, _ = route.matches(request.scope)
            if match == Match.FULL:
                action = route_action(route, request.method)
                require(
                    action is not None
                    and action in self.capabilities(request.state.user, request.state.trusted),
                    "permission_denied",
                    "Tu cuenta no tiene permiso para esta acción.",
                    403,
                )
                return

    def legacy_enabled(self):
        return self.store.get_setting("auth_policy", {}).get("legacy_basic", True) is True

    def set_legacy(self, enabled):
        with self.store.write() as c:
            require(
                enabled or c.execute("SELECT 1 FROM users WHERE active=1 AND level_access=0").fetchone(),
                "administrator_required",
                "Crea una cuenta activa de nivel 0 antes de retirar el acceso heredado.",
                409,
            )
            c.execute(
                "INSERT INTO settings VALUES('auth_policy',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                ('{"legacy_basic":true}' if enabled else '{"legacy_basic":false}',),
            )
            self.audit(c, "legacy_access.updated", "legacy", {"enabled": enabled})

    def permissions(self):
        with self.store.db.transaction(False) as c:
            return {
                "legacy_basic": self.legacy_enabled(),
                "levels": [dict(r) for r in c.execute("SELECT * FROM access_levels ORDER BY level")],
                "actions": [
                    {**dict(r), "label": ACTIONS[r["action"]]}
                    for r in c.execute("SELECT * FROM action_permissions ORDER BY action")
                    if r["action"] in ACTIONS
                ],
            }

    def set_permission(self, action, level):
        require(action in ACTIONS, "unknown_action", "Acción desconocida.", 404)
        with self.store.write() as c:
            c.execute("UPDATE action_permissions SET level=? WHERE action=?", (level, action))
            self.audit(c, "permission.updated", action, {"level": level})

    def pair(self, user_id):
        token = secrets.token_urlsafe(32)
        with self.store.write() as c:
            c.execute("DELETE FROM account_pairings WHERE user_id=? OR expires<?", (user_id, time.time()))
            c.execute(
                "INSERT INTO account_pairings VALUES(?,?,?)", (digest(token), user_id, time.time() + 120)
            )
        return token

    def redeem(self, token, label):
        with self.store.write() as c:
            row = c.execute(
                "SELECT p.user_id FROM account_pairings p JOIN users u ON u.id=p.user_id WHERE p.token_hash=? AND p.expires>? AND u.active=1",
                (digest(token), time.time()),
            ).fetchone()
            require(row is not None, "invalid_pairing", "El enlace ha caducado o ya se ha utilizado.", 401)
            c.execute("DELETE FROM account_pairings WHERE token_hash=?", (digest(token),))
            return self.issue_session(c, row["user_id"], label)

    def sessions(self, user_id):
        with self.store.db.transaction(False) as c:
            return [
                dict(r)
                for r in c.execute(
                    "SELECT id,label,created,expires FROM user_sessions WHERE user_id=? AND expires>? ORDER BY created DESC",
                    (user_id, time.time()),
                )
            ]

    def revoke(self, user_id, session_id):
        with self.store.write() as c:
            c.execute("DELETE FROM user_sessions WHERE id=? AND user_id=?", (session_id, user_id))
            self.audit(c, "session.revoked", user_id, {"session_id": session_id})
