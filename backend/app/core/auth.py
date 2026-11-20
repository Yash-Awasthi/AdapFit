"""
Authentication System — JWT tokens, password hashing, session management

Access tokens last 15 minutes; refresh tokens 30 days, single use, rotated on
every refresh. Presenting a refresh token that was already rotated means a copy
was stolen, so every session of that account ends. Changing or resetting the
password, suspension and erasure end every session too.
"""

# JWT handling — pure Python implementation (no external deps needed)
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
import uuid
from dataclasses import dataclass, field

from app.core.config import settings as _settings

_env_key = os.getenv("JWT_SECRET_KEY", "") or _settings.JWT_SECRET_KEY
if not _env_key:
    if os.getenv("ENVIRONMENT", "development") == "production":
        raise ValueError(
            "JWT_SECRET_KEY environment variable is required in production. "
            "Generate one with: python -c 'import secrets; print(secrets.token_hex(64))'"
        )
    import logging as _logging

    _logging.warning("JWT_SECRET_KEY not set — using random key for this session. Tokens will NOT survive restart.")
    _env_key = secrets.token_hex(64)
SECRET_KEY = _env_key
# Verify-only during a JWT key rotation: tokens signed with the old key keep
# working until they expire (at most REFRESH_TOKEN_EXPIRE_DAYS).
PREVIOUS_SECRET_KEY = os.getenv("JWT_SECRET_KEY_PREVIOUS", "")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 30
RESET_TOKEN_MINUTES = 30

# Account lockout settings
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_DURATION_MINUTES = 15


async def _log_audit_event(event_type: str, user_id: str = "", details: dict = None, ip: str = "", email: str = ""):
    from app.core import audit

    extra = dict(details or {})
    if email and not user_id:
        extra["email_hash"] = audit.email_hash(email)
    await audit.record(event_type, user_id=user_id, ip=ip, **extra)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("utf-8")


def _b64url_decode(data: str) -> bytes:
    padding = 4 - len(data) % 4
    if padding != 4:
        data += "=" * padding
    return base64.urlsafe_b64decode(data)


def _sign(payload: dict, secret: str, expires_at: float) -> str:
    header = {"alg": ALGORITHM, "typ": "JWT"}
    payload["exp"] = expires_at
    payload["iat"] = time.time()
    header_b64 = _b64url_encode(json.dumps(header).encode())
    payload_b64 = _b64url_encode(json.dumps(payload).encode())
    message = f"{header_b64}.{payload_b64}"
    signature = hmac.new(secret.encode(), message.encode(), hashlib.sha256).digest()
    signature_b64 = _b64url_encode(signature)
    return f"{header_b64}.{payload_b64}.{signature_b64}"


def _verify(token: str, secret: str) -> dict | None:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        header_b64, payload_b64, signature_b64 = parts
        message = f"{header_b64}.{payload_b64}"
        expected_sig = hmac.new(secret.encode(), message.encode(), hashlib.sha256).digest()
        actual_sig = _b64url_decode(signature_b64)
        if not hmac.compare_digest(expected_sig, actual_sig):
            return None
        payload = json.loads(_b64url_decode(payload_b64))
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except Exception:
        return None


# === Password Hashing (bcrypt-like using PBKDF2) ===


def hash_password(password: str) -> str:
    """Hash password with PBKDF2-HMAC-SHA256."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 310000)
    return f"pbkdf2:sha256:310000${salt}${dk.hex()}"


def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash."""
    try:
        parts = hashed.split("$")
        if len(parts) != 3:
            return False
        algo_info = parts[0]  # pbkdf2:sha256:310000
        salt = parts[1]
        stored_hash = parts[2]
        iterations = int(algo_info.split(":")[2])
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), iterations)
        return hmac.compare_digest(dk.hex(), stored_hash)
    except Exception:
        return False


def validate_password_strength(password: str) -> dict:
    """Validate password meets strength requirements."""
    errors = []
    if len(password) < 8:
        errors.append("Password must be at least 8 characters")
    if len(password) > 128:
        errors.append("Password must be at most 128 characters")
    if not any(c.isupper() for c in password):
        errors.append("Password must contain at least one uppercase letter")
    if not any(c.islower() for c in password):
        errors.append("Password must contain at least one lowercase letter")
    if not any(c.isdigit() for c in password):
        errors.append("Password must contain at least one digit")
    return {"valid": len(errors) == 0, "errors": errors}


# === Token Management ===


def create_access_token(user_id: str, role: str = "user", extra: dict | None = None) -> str:
    """Create JWT access token."""
    payload = {
        "sub": user_id,
        "role": role,
        "type": "access",
    }
    if extra:
        payload.update(extra)
    return _sign(payload, SECRET_KEY, time.time() + ACCESS_TOKEN_EXPIRE_MINUTES * 60)


def create_refresh_token(user_id: str) -> str:
    """Create JWT refresh token."""
    payload = {
        "sub": user_id,
        "type": "refresh",
        # Two refreshes in the same second must still produce distinct tokens.
        "jti": secrets.token_hex(8),
    }
    return _sign(payload, SECRET_KEY, time.time() + REFRESH_TOKEN_EXPIRE_DAYS * 86400)


def decode_token(token: str) -> dict | None:
    """Decode and validate JWT token."""
    payload = _verify(token, SECRET_KEY)
    if payload is None and PREVIOUS_SECRET_KEY:
        payload = _verify(token, PREVIOUS_SECRET_KEY)
    return payload


async def decode_access_token(token: str) -> dict | None:
    """An access token that is still valid; a refresh token is not a credential for API calls."""
    payload = decode_token(token)
    if not payload or payload.get("type") != "access" or not payload.get("sub"):
        return None
    if not await user_manager.token_current(payload):
        return None
    return payload


def create_token_pair(user_id: str, role: str = "user") -> dict:
    """Create access + refresh token pair."""
    return {
        "access_token": create_access_token(user_id, role),
        "refresh_token": create_refresh_token(user_id),
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }


# === Accounts ===


@dataclass
class User:
    id: str
    email: str
    username: str
    password_hash: str
    display_name: str = ""
    avatar_url: str = ""
    date_of_birth: str = ""
    gender: str = ""
    height: float = 0
    weight: float = 0
    units: str = "metric"
    role: str = "user"
    is_active: bool = True
    created_at: float = field(default_factory=time.time)
    last_login: float = 0
    sessions_revoked_at: float = 0  # access tokens issued before this no longer work

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "email": self.email,
            "username": self.username,
            "password_hash": self.password_hash,
            "display_name": self.display_name,
            "avatar_url": self.avatar_url,
            "date_of_birth": self.date_of_birth,
            "gender": self.gender,
            "height": self.height,
            "weight": self.weight,
            "units": self.units,
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.created_at,
            "last_login": self.last_login,
            "sessions_revoked_at": self.sessions_revoked_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> User:
        known = set(cls.__dataclass_fields__)
        return cls(**{k: v for k, v in data.items() if k in known})


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _public(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "display_name": user.display_name,
        "role": user.role,
    }


class UserManager:
    """
    User registration, authentication, and profile management.

    Nothing about an account is cached in the process: every call reads the
    store in app.core.accounts, and every change is written there before it is
    reported, so any number of workers agree on accounts, sessions and lockouts.
    """

    async def _user(self, user_id: str) -> User | None:
        from app.core.accounts import account_store

        record = await account_store.get(user_id) if user_id else None
        return User.from_dict(record) if record else None

    async def find(self, login: str) -> User | None:
        """The account with this email or username."""
        from app.core.accounts import account_store

        record = await account_store.find(login)
        return User.from_dict(record) if record else None

    async def token_current(self, payload: dict) -> bool:
        """False once the account is gone, suspended, or its sessions were ended after the token was issued."""
        user = await self._user(str(payload.get("sub", "")))
        if user is None or not user.is_active:
            return False
        return float(payload.get("iat", 0)) >= user.sessions_revoked_at

    async def _persist(self, user: User) -> None:
        from app.core.accounts import account_store

        await account_store.save(user.to_dict())

    async def _issue(self, user: User) -> dict:
        from app.core.accounts import session_store

        tokens = create_token_pair(user.id, user.role)
        expiry = time.time() + REFRESH_TOKEN_EXPIRE_DAYS * 86400
        await session_store.add(_token_hash(tokens["refresh_token"]), user.id, expiry)
        return tokens

    async def revoke_sessions(self, user_id: str, reason: str) -> None:
        """End every session: refresh tokens are deleted and access tokens issued until now stop working."""
        from app.core.accounts import session_store

        user = await self._user(user_id)
        if user is not None:
            user.sessions_revoked_at = time.time()
            await self._persist(user)
        await session_store.remove_user(user_id)
        await _log_audit_event("sessions_revoked", user_id=user_id, details={"reason": reason})

    async def register(
        self,
        email: str,
        username: str,
        password: str,
        display_name: str = "",
        birth_date: str = "",
        consent: dict | None = None,
        guardian_email: str = "",
        ip: str = "",
    ) -> dict:
        from app.core import privacy

        if await self.find(email):
            return {"error": "Email already registered"}
        if await self.find(username):
            return {"error": "Username already taken"}
        pw_check = validate_password_strength(password)
        if not pw_check["valid"]:
            return {"error": "Weak password", "details": pw_check["errors"]}
        try:
            privacy.validate_signup(birth_date, consent or {}, guardian_email, email)
        except ValueError as exc:
            return {"error": str(exc)}
        # A UUID rather than an opaque token, so the account id is also the
        # primary key of the profile row every personalization feature reads.
        user_id = str(uuid.uuid4())
        user = User(
            id=user_id,
            email=email.lower(),
            username=username.lower(),
            password_hash=hash_password(password),
            display_name=display_name or username,
            date_of_birth=birth_date,
        )
        await self._persist(user)
        consent_state = privacy.start(user_id, birth_date, consent or {}, guardian_email)
        if consent_state["guardian_pending"]:
            consent_state["guardian_email_sent"] = await privacy.send_guardian_link(user_id)
        tokens = await self._issue(user)
        await _log_audit_event("register", user_id=user_id, ip=ip)
        return {"user": _public(user), "tokens": tokens, "privacy": consent_state}

    async def login(self, email: str, password: str, ip: str = "") -> dict:
        email_lower = email.lower()
        now = time.time()
        failures = _login_failures.get(email_lower) or {}

        lockout_until = failures.get("locked_until", 0)
        if lockout_until > now:
            remaining = int((lockout_until - now) / 60) + 1
            locked = await self.find(email_lower)
            await _log_audit_event(
                "login_locked",
                user_id=locked.id if locked else "",
                email=email_lower,
                details={"minutes_remaining": remaining},
                ip=ip,
            )
            return {"error": f"Account locked. Try again in {remaining} minutes."}
        if lockout_until:
            _login_failures.pop(email_lower, None)
            failures = {}

        user = await self.find(email_lower)
        if user is None or user.email != email_lower:
            await _log_audit_event("login_failed_unknown_email", email=email_lower, ip=ip)
            # Hash anyway: an unknown email must not answer faster than a wrong password.
            verify_password(password, hash_password(password))
            return {"error": "Invalid credentials"}
        if not verify_password(password, user.password_hash):
            cutoff = now - LOCKOUT_DURATION_MINUTES * 60
            attempts = [t for t in failures.get("attempts", []) if t > cutoff] + [now]
            failures = {"attempts": attempts}
            await _log_audit_event(
                "login_failed_bad_password", user_id=user.id, ip=ip, details={"attempts": len(attempts)}
            )
            if len(attempts) >= MAX_FAILED_ATTEMPTS:
                failures["locked_until"] = now + LOCKOUT_DURATION_MINUTES * 60
                await _log_audit_event("account_locked", user_id=user.id, ip=ip, details={"attempts": len(attempts)})
            _login_failures[email_lower] = failures
            return {"error": "Invalid credentials"}
        if not user.is_active:
            await _log_audit_event("login_disabled_account", user_id=user.id, ip=ip)
            return {"error": "Account disabled"}

        _login_failures.pop(email_lower, None)
        user.last_login = now
        await self._persist(user)
        from app.core import privacy

        privacy.on_login(user.id)
        tokens = await self._issue(user)

        await _log_audit_event("login_success", user_id=user.id, ip=ip)
        return {"user": _public(user), "tokens": tokens}

    async def refresh(self, refresh_token: str, ip: str = "") -> dict:
        from app.core.accounts import session_store

        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            return {"error": "Invalid refresh token"}
        digest = _token_hash(refresh_token)
        owner = await session_store.rotated_owner(digest)
        if owner:
            await _log_audit_event("refresh_token_reuse", user_id=owner, ip=ip)
            await self.revoke_sessions(owner, "refresh_token_reuse")
            return {"error": "Refresh token revoked"}
        # Taking the session out is the rotation: of two requests racing with one token, one gets nothing.
        session = await session_store.consume(digest)
        if session is None:
            return {"error": "Refresh token revoked"}
        user_id, expiry = session
        if expiry < time.time():
            return {"error": "Refresh token expired"}
        await session_store.add_rotated(digest, user_id, expiry)
        user = await self._user(payload["sub"])
        if not user or not user.is_active or user.id != user_id:
            return {"error": "User not found or inactive"}
        return {"tokens": await self._issue(user)}

    async def logout(self, refresh_token: str) -> dict:
        from app.core.accounts import session_store

        await session_store.remove(_token_hash(refresh_token))
        return {"logged_out": True}

    async def get_user(self, user_id: str) -> dict | None:
        user = await self._user(user_id)
        if not user:
            return None
        record = user.to_dict()
        record.pop("password_hash")
        return record

    async def update_profile(self, user_id: str, updates: dict) -> dict:
        user = await self._user(user_id)
        if not user:
            return {"error": "User not found"}
        allowed_fields = {"display_name", "avatar_url", "date_of_birth", "gender", "height", "weight", "units"}
        for key, value in updates.items():
            if key in allowed_fields:
                setattr(user, key, value)
        await self._persist(user)
        return {"updated": True, "user": await self.get_user(user_id)}

    async def change_password(self, user_id: str, current_password: str, new_password: str) -> dict:
        """Other devices are signed out; this one gets a fresh token pair."""
        user = await self._user(user_id)
        if not user or not verify_password(current_password, user.password_hash):
            return {"error": "Invalid credentials"}
        pw_check = validate_password_strength(new_password)
        if not pw_check["valid"]:
            return {"error": "Weak password", "details": pw_check["errors"]}
        user.password_hash = hash_password(new_password)
        await self._persist(user)
        await _log_audit_event("password_changed", user_id=user_id)
        await self.revoke_sessions(user_id, "password_changed")
        return {"changed": True, "tokens": await self._issue(user)}

    async def request_password_reset(self, email: str, ip: str = "") -> bool:
        """Email a single-use link. The route answers the same whether or not the email has an account."""
        from app.core.config import settings
        from app.core.mailer import send_mail

        user = await self.find(email.strip().lower())
        if not user or not user.is_active or user.email != email.strip().lower():
            await _log_audit_event("password_reset_unknown_email", email=email, ip=ip)
            return False
        for key in [k for k, v in _reset_tokens.peek_items() if v["user_id"] == user.id]:
            del _reset_tokens[key]
        token = secrets.token_urlsafe(32)
        _reset_tokens[_token_hash(token)] = {"user_id": user.id, "expires_at": time.time() + RESET_TOKEN_MINUTES * 60}
        link = f"{settings.PUBLIC_BASE_URL.rstrip('/')}{settings.API_V1_STR}/auth/reset-password/{token}"
        await _log_audit_event("password_reset_requested", user_id=user.id, ip=ip)
        return await send_mail(
            user.email,
            "Reset your AdapFit password",
            (
                "Someone asked to reset the password of your AdapFit account. If it was you, open this link within "
                f"{RESET_TOKEN_MINUTES} minutes:\n\n{link}\n\nIf it was not you, ignore this email; your password "
                "has not changed."
            ),
        )

    def reset_link_valid(self, token: str) -> bool:
        link = _reset_tokens.peek(_token_hash(token))
        return bool(link) and link["expires_at"] > time.time()

    async def reset_password(self, token: str, new_password: str, ip: str = "") -> dict:
        digest = _token_hash(token)
        if not self.reset_link_valid(token):
            return {"error": "This link has expired or was already used"}
        pw_check = validate_password_strength(new_password)
        if not pw_check["valid"]:
            return {"error": "Weak password", "details": pw_check["errors"]}
        user = await self._user(_reset_tokens.pop(digest)["user_id"])
        if not user or not user.is_active:
            return {"error": "This link has expired or was already used"}
        user.password_hash = hash_password(new_password)
        _login_failures.pop(user.email, None)
        await self._persist(user)
        await _log_audit_event("password_reset", user_id=user.id, ip=ip)
        await self.revoke_sessions(user.id, "password_reset")
        return {"reset": True}

    async def all_users(self) -> list[User]:
        from app.core.accounts import account_store

        return [User.from_dict(r) for r in await account_store.load_all()]

    async def list_users(self, limit: int = 50) -> list[dict]:
        return [
            {**_public(u), "is_active": u.is_active, "created_at": u.created_at}
            for u in (await self.all_users())[:limit]
        ]

    async def suspend_user(self, user_id: str) -> dict:
        user = await self._user(user_id)
        if not user:
            return {"error": "User not found"}
        user.is_active = False
        await self._persist(user)
        await self.revoke_sessions(user_id, "suspended")
        return {"suspended": True}

    async def delete_user(self, user_id: str) -> dict:
        from app.core.accounts import account_store

        user = await self._user(user_id)
        if not user:
            return {"error": "User not found"}
        await self.revoke_sessions(user_id, "erased")
        await account_store.delete(user_id)
        from app.core import durable
        from app.core.storage import storage

        await storage.erase_user(user_id)
        await durable.erase_user(user_id)
        await _log_audit_event("account_erased", user_id=user_id)
        return {"deleted": True}

    async def request_deletion(self, user_id: str, password: str) -> dict:
        """Erase after a grace period; the password proves it is the owner, not someone holding the phone."""
        from app.core import privacy

        user = await self._user(user_id)
        if not user or not verify_password(password, user.password_hash):
            return {"error": "Invalid credentials"}
        due = privacy.request_deletion(user_id)
        await _log_audit_event("deletion_requested", user_id=user_id)
        return {"deletion_due_at": due, "grace_minutes": privacy.DELETION_GRACE_SECONDS // 60}


from app.core.durable import durable_dict  # noqa: E402

# sha256(token) -> {"user_id", "expires_at"}
_reset_tokens = durable_dict("app.core.auth.reset_tokens")
# email -> {"attempts": [timestamps], "locked_until"}; in the store, so a lockout holds across workers
_login_failures = durable_dict("app.core.auth.login_failures")
user_manager = UserManager()
