"""LAN access configuration, local QR codes and DHCP-aware mDNS discovery."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import secrets
import threading
import time
from pathlib import Path

import ifaddr
import qrcode
import qrcode.image.svg
from zeroconf import IPVersion, ServiceInfo, Zeroconf

from .errors import require


def private_ipv4(address):
    import ipaddress

    try:
        ip = ipaddress.IPv4Address(address)
        return any(
            ip in ipaddress.IPv4Network(network)
            for network in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
        )
    except ValueError:
        return False


def lan_addresses():
    return sorted(
        [
            {"address": ip.ip, "adapter": adapter.nice_name}
            for adapter in ifaddr.get_adapters()
            for ip in adapter.ips
            if isinstance(ip.ip, str) and private_ipv4(ip.ip)
        ],
        key=lambda item: (not item["address"].startswith("192.168."), item["address"]),
    )


def read_network(directory):
    try:
        value = json.loads((Path(directory) / "network.json").read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise TypeError
        return {
            "enabled": value.get("enabled") is True,
            "username": value.get("username", "taller"),
            "password_hash": value.get("password_hash", ""),
            "revision": int(value.get("revision", 0)),
        }
    except (OSError, ValueError, TypeError):
        return {"enabled": False, "username": "taller", "password_hash": "", "revision": 0}


def configured_host(settings):
    config = read_network(settings.data_dir)
    return "0.0.0.0" if config["enabled"] and config["password_hash"] else "127.0.0.1"


def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 210_000).hex()
    return f"pbkdf2_sha256$210000${salt}${digest}"


def verify_password(password, encoded):
    try:
        algorithm, rounds, salt, digest = encoded.split("$")
        if algorithm != "pbkdf2_sha256" or int(rounds) != 210_000:
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(rounds)).hex()
        return hmac.compare_digest(actual, digest)
    except (ValueError, AttributeError):
        return False


class NetworkAccess:
    def __init__(self, settings, store):
        self.settings, self.store = settings, store
        identity = hashlib.sha256(str(settings.data_dir.resolve()).casefold().encode()).hexdigest()[:8]
        self.hostname = f"projectbench-{identity}.local"
        self.preferred_hostname = "ProjectBench.lan"
        self.lock = threading.RLock()
        self.stopped = threading.Event()
        self.thread = None
        self.mdns_state = "inactive"
        self._addresses, self._address_time = [], 0
        self._auth_cache = {}

    def addresses(self, refresh=False):
        with self.lock:
            if refresh or time.monotonic() - self._address_time > 10:
                try:
                    self._addresses = lan_addresses()
                except OSError:
                    self._addresses = []
                self._address_time = time.monotonic()
            return self._addresses.copy()

    def host_allowed(self, host):
        return bool(host) and (
            host.lower() in {h.lower() for h in self.settings.allowed_hosts}
            or "*" in self.settings.allowed_hosts
            or host.lower() in {self.hostname, self.preferred_hostname.lower()}
            or host in {item["address"] for item in self.addresses()}
        )

    def credentials(self):
        config = read_network(self.settings.data_dir)
        if self.settings.password:
            return True, self.settings.username, self.settings.password, "environment"
        return (
            bool(config["enabled"] and config["password_hash"]),
            config["username"],
            config["password_hash"],
            "saved",
        )

    def authenticate(self, header):
        enabled, username, credential, mode = self.credentials()
        if not enabled:
            return False
        key = hashlib.sha256((header + credential + username).encode()).hexdigest()
        if self._auth_cache.get(key, 0) > time.monotonic():
            return True
        try:
            scheme, raw = header.split(" ", 1)
            if scheme.lower() != "basic" or len(raw) > 2048:
                return False
            supplied_user, password = base64.b64decode(raw, validate=True).decode("utf-8").split(":", 1)
            valid = hmac.compare_digest(supplied_user.encode(), username.encode()) and (
                hmac.compare_digest(password.encode(), credential.encode())
                if mode == "environment"
                else verify_password(password, credential)
            )
        except (ValueError, UnicodeError):
            return False
        if valid:
            if len(self._auth_cache) > 32:
                self._auth_cache.clear()
            self._auth_cache[key] = time.monotonic() + 30
        return valid

    def status(self, local=False):
        config = read_network(self.settings.data_dir)
        enabled, username, _, mode = self.credentials()
        running = self.settings.bind_host == "0.0.0.0" and enabled
        scheme = "https" if self.settings.tls else "http"
        suffix = "" if self.settings.port == (443 if self.settings.tls else 80) else f":{self.settings.port}"
        return {
            "enabled": enabled,
            "active": running,
            "revision": config["revision"],
            "username": username,
            "has_password": bool(config["password_hash"]),
            "can_manage": local and mode != "environment",
            "managed": self.settings.managed,
            "external_configuration": mode == "environment",
            "port": self.settings.port,
            "stable_hostname": self.hostname,
            "stable_url": f"{scheme}://{self.hostname}{suffix}/",
            "preferred_hostname": self.preferred_hostname,
            "preferred_url": f"{scheme}://{self.preferred_hostname}{suffix}/",
            "addresses": [
                {**item, "url": f"{scheme}://{item['address']}{suffix}/"} for item in self.addresses()
            ],
            "mdns": self.mdns_state,
            "restart_required": config["enabled"] != running,
            "transport": scheme,
        }

    @staticmethod
    def payload(change):
        raw = change.password.get_secret_value() if change.password else ""
        return {
            "revision": change.expected_revision,
            "enabled": change.enabled,
            "username": change.username,
            "password_digest": hashlib.sha256(raw.encode()).hexdigest(),
        }

    def validate(self, change):
        config = read_network(self.settings.data_dir)
        require(
            not self.settings.password,
            "external_configuration",
            "Las credenciales se gestionan mediante variables de entorno.",
            409,
        )
        require(
            config["revision"] == change.expected_revision,
            "revision_conflict",
            "La vinculación cambió. Actualiza la pestaña.",
            409,
        )
        require(
            not change.enabled or change.password or config["password_hash"],
            "password_required",
            "Define una contraseña de al menos 12 caracteres para activar la LAN.",
        )
        if change.enabled != config["enabled"]:
            require(
                not self.store_tools.active,
                "active_tasks",
                "Espera a que terminen las herramientas antes de cambiar el acceso LAN.",
                409,
            )
        return config

    def preview(self, change):
        with self.lock:
            config = self.validate(change)
            return {
                "plan": {
                    "enabled": change.enabled,
                    "username": change.username,
                    "password_changed": change.password is not None,
                    "restart_required": change.enabled != config["enabled"],
                },
                "confirmation_token": self.store.confirmations.issue("network", self.payload(change)),
                "expires_in": 300,
            }

    def apply(self, change, token):
        with self.lock:
            self.store.confirmations.verify(token, "network", self.payload(change))
            config = self.validate(change)
            value = {
                "enabled": change.enabled,
                "username": change.username,
                "password_hash": hash_password(change.password.get_secret_value())
                if change.password
                else config["password_hash"],
                "revision": config["revision"] + 1,
            }
            target = self.settings.data_dir / "network.json"
            temporary = target.with_name(".network-" + secrets.token_hex(8) + ".tmp")
            try:
                with temporary.open("x", encoding="utf-8") as stream:
                    json.dump(value, stream)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, target)
            finally:
                temporary.unlink(missing_ok=True)
            with self.store.write() as connection:
                self.store.event(connection, "network.updated", "system", "lan", {"enabled": change.enabled})
            self._auth_cache.clear()
            return {
                "saved": True,
                "restart_required": change.enabled != config["enabled"],
                "managed": self.settings.managed,
            }

    def qr(self, target="stable", address=None):
        status = self.status()
        url = status["stable_url"]
        if target == "lan":
            url = status["preferred_url"]
        if target == "ipv4":
            matches = [item["url"] for item in status["addresses"] if item["address"] == address]
            require(matches, "address_changed", "La IP ya no está disponible. Actualiza la vinculación.", 409)
            url = matches[0]
        image = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathFillImage, border=4)
        return image.to_string()

    def start(self):
        if self.settings.bind_host != "0.0.0.0" or not self.credentials()[0]:
            return
        self.thread = threading.Thread(target=self._announce, daemon=True)
        self.thread.start()

    def _announce(self):
        zc = None
        prior = None
        info = None
        while not self.stopped.is_set():
            try:
                addresses = tuple(item["address"] for item in self.addresses(refresh=True))
                if addresses != prior:
                    if zc:
                        if info:
                            zc.unregister_service(info)
                        zc.close()
                        zc = None
                    info = None
                    if addresses:
                        zc = Zeroconf(interfaces=list(addresses), ip_version=IPVersion.V4Only)
                        service = "_https._tcp.local." if self.settings.tls else "_http._tcp.local."
                        info = ServiceInfo(
                            service,
                            self.hostname.split(".")[0] + "." + service,
                            parsed_addresses=list(addresses),
                            port=self.settings.port,
                            server=self.hostname + ".",
                            properties={"path": "/", "application": "ProjectBench"},
                        )
                        zc.register_service(info)
                        self.mdns_state = "advertised"
                    else:
                        self.mdns_state = "no_network"
                    prior = addresses
            except Exception:
                logging.getLogger(__name__).exception("No se pudo anunciar ProjectBench por mDNS")
                self.mdns_state = "unavailable"
                prior = None
            if self.stopped.wait(15):
                break
        if zc:
            if info:
                zc.unregister_service(info)
            zc.close()

    def close(self):
        self.stopped.set()
        if self.thread:
            self.thread.join(timeout=5)
