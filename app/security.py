"""Password hashing, signed session tokens, RBAC guards, and rate limiting."""

from collections import defaultdict, deque
import hashlib
import hmac
import json
import secrets
import time
import base64
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.app.config import get_settings
from backend.app.database import get_db
from backend.app.models import AuditLog, User

SESSION_COOKIE_NAME = "angdaan_session"
SESSION_TTL_SECONDS = 60 * 60 * 12  # 12 hours


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash password with PBKDF2-HMAC-SHA256 and per-user random salt."""
    actual_salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        actual_salt.encode("utf-8"),
        200_000,
    ).hex()
    return f"pbkdf2_sha256${actual_salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Constant-time verification against stored PBKDF2 hash."""
    try:
        scheme, salt, expected = stored_hash.split("$", 2)
    except ValueError:
        return False
    if scheme != "pbkdf2_sha256":
        return False
    candidate = hash_password(password, salt=salt)
    return hmac.compare_digest(candidate, stored_hash)


def hash_token(token: str) -> str:
    """Hash withdrawal tokens so raw tokens are never stored in the DB."""
    secret = get_settings().secret_key.encode("utf-8")
    return hmac.new(secret, token.encode("utf-8"), hashlib.sha256).hexdigest()


def create_session_token(user: User) -> str:
    """Create an HMAC-SHA256 signed session payload."""
    payload = {
        "uid": user.id,
        "role": user.role,
        "inst": user.institution_id,
        "exp": int(time.time()) + SESSION_TTL_SECONDS,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii")
    sig = hmac.new(
        get_settings().secret_key.encode("utf-8"),
        b64.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{b64}.{sig}"


def decode_session_token(token: str) -> dict | None:
    """Validate signature and expiry of a session token."""
    if not token or "." not in token:
        return None
    b64, sig = token.split(".", 1)
    expected_sig = hmac.new(
        get_settings().secret_key.encode("utf-8"),
        b64.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        return None
    try:
        payload = json.loads(base64.urlsafe_b64decode(b64.encode("ascii")).decode("utf-8"))
    except Exception:
        return None
    if int(payload.get("exp", 0)) < int(time.time()):
        return None
    return payload


def extract_token(request: Request) -> str | None:
    """Read session token from HTTPOnly cookie or Bearer header."""
    cookie_token = request.cookies.get(SESSION_COOKIE_NAME)
    if cookie_token:
        return cookie_token
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:].strip()
    return None


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    """Authenticate current user from signed session token."""
    token = extract_token(request)
    payload = decode_session_token(token or "")
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in with a demo account.",
        )
    user = db.get(User, int(payload["uid"]))
    if not user or user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User session is invalid or inactive.",
        )
    return user


def require_institution_staff(user: User = Depends(get_current_user)) -> User:
    """Ensure the caller is an institution staff user bound to an institution."""
    if user.role != "institution_staff" or not user.institution_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Institution staff role required.",
        )
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    """Ensure the caller has the platform admin role."""
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Platform administrator role required.",
        )
    return user


def record_audit(
    db: Session,
    *,
    actor_user_id: int | None,
    actor_role: str,
    action: str,
    entity_type: str,
    entity_id: str | int,
    metadata: dict | None = None,
) -> None:
    """Append an audit log entry without storing raw sensitive contact fields."""
    entry = AuditLog(
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        metadata_json=json.dumps(metadata or {}, ensure_ascii=False),
    )
    db.add(entry)


class SlidingWindowRateLimiter:
    """Lightweight per-IP sliding-window rate limiter for public endpoints."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, limit_per_minute: int) -> None:
        now = time.monotonic()
        window = self._hits[key]
        while window and now - window[0] > 60.0:
            window.popleft()
        if len(window) >= limit_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please wait a moment before trying again.",
            )
        window.append(now)


rate_limiter = SlidingWindowRateLimiter()


def enforce_rate_limit(request: Request) -> None:
    """FastAPI dependency enforcing per-IP rate limits on public POST routes."""
    settings = get_settings()
    if settings.app_env == "test":
        return
    client_ip = request.client.host if request.client else "unknown"
    rate_limiter.check(f"{client_ip}:{request.url.path}", settings.rate_limit_per_minute)
