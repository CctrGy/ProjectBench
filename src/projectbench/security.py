from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

from .database import encode
from .errors import DomainError


class Confirmations:
    def __init__(self, data_dir: Path):
        path = data_dir / "confirmation.key"
        try:
            with path.open("xb") as stream:
                stream.write(secrets.token_bytes(32))
                stream.flush()
                os.fsync(stream.fileno())
        except FileExistsError:
            pass
        self.secret = path.read_bytes()
        if len(self.secret) != 32:
            raise RuntimeError("La clave local de confirmación no es válida.")

    def issue(self, action, payload):
        raw = encode(
            {
                "action": action,
                "digest": hashlib.sha256(encode(payload).encode()).hexdigest(),
                "expires": int(time.time()) + 300,
            }
        ).encode()
        signature = hmac.new(self.secret, raw, hashlib.sha256).digest()
        return base64.urlsafe_b64encode(raw).decode() + "." + signature.hex()

    def verify(self, token, action, payload):
        try:
            content, signature = token.split(".")
            raw = base64.urlsafe_b64decode(content)
            expected = hmac.new(self.secret, raw, hashlib.sha256).hexdigest()
            record = json.loads(raw)
            valid = hmac.compare_digest(expected, signature) and record["expires"] >= time.time()
            valid = valid and record["action"] == action
            valid = valid and record["digest"] == hashlib.sha256(encode(payload).encode()).hexdigest()
            if not valid:
                raise ValueError
        except (ValueError, KeyError, TypeError, AttributeError):
            raise DomainError(
                "confirmation_required", "Previsualiza y confirma este plan concreto antes de aplicarlo.", 409
            ) from None
