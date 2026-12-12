"""HTTP account endpoints. Network availability remains a separate policy."""

import base64

import qrcode
import qrcode.image.svg
from fastapi import Request, Response

from .accounts import COOKIE, SESSION_SECONDS
from .errors import require
from .models import (
    AccessLevel,
    AccountCreate,
    AccountLogin,
    AccountUpdate,
    LegacyAccessUpdate,
    PairingRedeem,
    PermissionUpdate,
    ProfileUpdate,
)


def register_accounts(app):
    def service(request):
        return request.app.state.accounts

    def own(request):
        require(
            request.state.user is not None, "account_required", "Inicia sesión con una cuenta personal.", 401
        )
        return request.state.user

    def cookie(response, request, token):
        response.set_cookie(
            COOKIE,
            token,
            max_age=SESSION_SECONDS,
            httponly=True,
            secure=request.url.scheme == "https" or app.state.settings.tls,
            samesite="strict",
            path="/",
        )

    @app.get("/api/v1/auth/session", tags=["Sesión"])
    def session(request: Request):
        accounts = service(request)
        return {
            "user": request.state.user,
            "trusted_local": request.state.trusted == "local",
            "local_connection": request.state.local,
            "legacy_access": request.state.trusted == "legacy",
            "authenticated": bool(request.state.user or request.state.trusted),
            "capabilities": accounts.capabilities(request.state.user, request.state.trusted),
        }

    @app.post("/api/v1/auth/login", tags=["Sesión"])
    def login(data: AccountLogin, request: Request, response: Response):
        token = service(request).login(data, request.client.host)
        cookie(response, request, token)
        return {"ok": True}

    @app.post("/api/v1/auth/logout", tags=["Sesión"])
    def logout(request: Request, response: Response):
        user = request.state.user
        if user:
            service(request).revoke(user["id"], user["session_id"])
        response.delete_cookie(COOKIE, path="/")
        return {"ok": True}

    @app.get("/api/v1/auth/profile", tags=["Sesión"])
    def profile(request: Request):
        return own(request)

    @app.patch("/api/v1/auth/profile", tags=["Sesión"])
    def save_profile(data: ProfileUpdate, request: Request):
        return service(request).update(own(request)["id"], data, own=True)

    @app.get("/api/v1/auth/devices", tags=["Sesión"])
    def devices(request: Request):
        return service(request).sessions(own(request)["id"])

    @app.delete("/api/v1/auth/devices/{session_id}", tags=["Sesión"])
    def revoke_device(session_id: str, request: Request):
        service(request).revoke(own(request)["id"], session_id)
        return {"ok": True}

    @app.post("/api/v1/auth/pair", tags=["Sesión"])
    def pair(request: Request):
        user = own(request)
        token = service(request).pair(user["id"])
        # Fragment is not sent to the server or recorded in access logs.
        network = request.app.state.network.status(local=False)
        url = network["preferred_url"] + "#vincular/" + token
        image = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathFillImage, border=4)
        return {
            "expires_in": 120,
            "url": url,
            "qr_base64": base64.b64encode(image.to_string()).decode("ascii"),
        }

    @app.post("/api/v1/auth/redeem", tags=["Sesión"])
    def redeem(data: PairingRedeem, request: Request, response: Response):
        cookie(response, request, service(request).redeem(data.token, data.label))
        return {"ok": True}

    @app.get("/api/v1/accounts", tags=["Cuentas"])
    def users(request: Request):
        return service(request).users()

    @app.post("/api/v1/accounts", status_code=201, tags=["Cuentas"])
    def create(data: AccountCreate, request: Request):
        return service(request).create(data)

    @app.patch("/api/v1/accounts/{user_id}", tags=["Cuentas"])
    def update(user_id: str, data: AccountUpdate, request: Request):
        return service(request).update(user_id, data)

    @app.get("/api/v1/permissions", tags=["Permisos"])
    def permissions(request: Request):
        return service(request).permissions()

    @app.put("/api/v1/permissions/legacy", tags=["Permisos"])
    def legacy(data: LegacyAccessUpdate, request: Request):
        service(request).set_legacy(data.enabled)
        return {"enabled": data.enabled}

    @app.post("/api/v1/permissions/levels", status_code=201, tags=["Permisos"])
    def level(data: AccessLevel, request: Request):
        require(data.level != 0, "protected_level", "El nivel 0 está reservado al acceso completo.")
        accounts = service(request)
        with accounts.store.write() as c:
            c.execute("INSERT INTO access_levels VALUES(?,?)", (data.level, data.name))
            accounts.audit(c, "level.created", str(data.level), {"level": data.level, "name": data.name})
        return data

    @app.put("/api/v1/permissions/levels/{level}", tags=["Permisos"])
    def rename_level(level: int, data: AccessLevel, request: Request):
        require(
            level != 0 and data.level == level,
            "protected_level",
            "El número del nivel es estable; el nivel 0 está protegido.",
        )
        accounts = service(request)
        with accounts.store.write() as c:
            require(
                c.execute("UPDATE access_levels SET name=? WHERE level=?", (data.name, level)).rowcount,
                "not_found",
                "Nivel no encontrado.",
                404,
            )
            accounts.audit(c, "level.updated", str(level), {"level": level, "name": data.name})
        return data

    @app.delete("/api/v1/permissions/levels/{level}", tags=["Permisos"])
    def delete_level(level: int, request: Request):
        require(level != 0, "protected_level", "El nivel 0 no se puede eliminar.")
        accounts = service(request)
        with accounts.store.write() as c:
            require(
                c.execute("DELETE FROM access_levels WHERE level=?", (level,)).rowcount,
                "not_found",
                "Nivel no encontrado.",
                404,
            )
            accounts.audit(c, "level.deleted", str(level), {"level": level})
        return {"ok": True}

    @app.put("/api/v1/permissions/actions/{action}", tags=["Permisos"])
    def permission(action: str, data: PermissionUpdate, request: Request):
        service(request).set_permission(action, data.level)
        return {"action": action, "level": data.level}
