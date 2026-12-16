import base64
import hashlib
import hmac
import json
import logging
import os
import secrets
import time
from fastapi import Header, HTTPException, Depends

log = logging.getLogger("auth")

TOKEN_TTL_SECONDS = int(os.getenv("AUTH_TOKEN_DAYS", "30")) * 86400

AUTH_SECRET = os.getenv("AUTH_SECRET", "").strip()
if not AUTH_SECRET:
    # No fixed secret: sessions still work, but everyone is logged out when the backend restarts.
    AUTH_SECRET = secrets.token_hex(32)
    log.warning("AUTH_SECRET is not set: using a random one, sessions end on every restart.")


def _load_users() -> dict:
    """Two fixed accounts, configured through the environment. An account without a password is disabled."""
    accounts = [
        (os.getenv("ADMIN_USERNAME", "admin"), os.getenv("ADMIN_PASSWORD", ""), "admin", "Administrator"),
        (os.getenv("TECH_USERNAME", "tehnician"), os.getenv("TECH_PASSWORD", ""), "tehnician", "Tehnician"),
    ]
    users = {}
    for username, password, role, name in accounts:
        username = username.strip().lower()
        if not password:
            log.warning("No password set for the %s account (%s): it is disabled.", role, username)
            continue
        users[username] = {"password": password, "role": role, "name": name}
    return users


USERS = _load_users()


def check_password(username: str, password: str) -> dict | None:
    user = USERS.get((username or "").strip().lower())
    if user and hmac.compare_digest(user["password"].encode("utf-8"), (password or "").encode("utf-8")):
        return user
    return None


def create_token(username: str, role: str) -> str:
    payload = {
        "sub": username,
        "role": role,
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    p_b64 = base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")
    sig = hmac.new(AUTH_SECRET.encode("utf-8"), p_b64.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{p_b64}.{sig}"


def verify_token(token: str) -> dict | None:
    try:
        parts = token.split(".")
        if len(parts) != 2:
            return None
        p_b64, sig = parts
        expected_sig = hmac.new(AUTH_SECRET.encode("utf-8"), p_b64.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            return None
        padding = "=" * (-len(p_b64) % 4)
        raw = base64.urlsafe_b64decode(p_b64 + padding)
        payload = json.loads(raw.decode("utf-8"))
        if payload.get("exp", 0) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def get_current_user(authorization: str | None = Header(None)) -> dict:
    if not authorization:
        raise HTTPException(status_code=401, detail="Autentificare necesară")
    token = authorization.replace("Bearer ", "").strip()
    user = verify_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Sesiune expirată sau token invalid")
    return user


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Acces interzis: această acțiune necesită rol de Administrator")
    return user
