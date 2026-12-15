import hashlib
import hmac
import re
import secrets

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text

from app.db.session import direct_engine

SESSION_DAYS = 7
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

bearer = HTTPBearer(auto_error=False)


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    parts = stored.split("$")
    if len(parts) != 3 or parts[0] != "scrypt":
        return False
    try:
        salt = bytes.fromhex(parts[1])
    except ValueError:
        return False
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return hmac.compare_digest(digest.hex(), parts[2])


DUMMY_HASH = hash_password(secrets.token_hex(16))


def normalize_email(email: str) -> str:
    return email.strip().lower()


def valid_email(email: str) -> bool:
    return len(email) <= 254 and bool(EMAIL_RE.fullmatch(email))


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def init_tables() -> None:
    with direct_engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS app_users (
                    id BIGSERIAL PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS app_sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_id BIGINT NOT NULL REFERENCES app_users(id) ON DELETE CASCADE,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    expires_at TIMESTAMPTZ NOT NULL
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS app_chats (
                    id BIGSERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL REFERENCES app_users(id) ON DELETE CASCADE,
                    title TEXT NOT NULL DEFAULT 'New chat',
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS app_datasets (
                    id BIGSERIAL PRIMARY KEY,
                    table_name TEXT NOT NULL,
                    user_id BIGINT NOT NULL REFERENCES app_users(id) ON DELETE CASCADE,
                    chat_id BIGINT REFERENCES app_chats(id) ON DELETE CASCADE,
                    row_count INTEGER,
                    column_profile JSONB,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                )
                """
            )
        )
        # Upgrade tables created before chats existed.
        conn.execute(
            text(
                "ALTER TABLE app_datasets ADD COLUMN IF NOT EXISTS chat_id BIGINT "
                "REFERENCES app_chats(id) ON DELETE CASCADE"
            )
        )
        conn.execute(
            text("ALTER TABLE app_datasets ADD COLUMN IF NOT EXISTS row_count INTEGER")
        )
        conn.execute(
            text("ALTER TABLE app_datasets ADD COLUMN IF NOT EXISTS column_profile JSONB")
        )
        conn.execute(
            text(
                "CREATE INDEX IF NOT EXISTS app_datasets_chat_idx "
                "ON app_datasets(chat_id)"
            )
        )


def create_user(email: str, password: str) -> dict:
    email = normalize_email(email)
    if not valid_email(email):
        raise HTTPException(status_code=400, detail="Enter a valid email address.")
    if len(password) < 8:
        raise HTTPException(
            status_code=400, detail="Password must be at least 8 characters."
        )
    with direct_engine.begin() as conn:
        existing = conn.execute(
            text("SELECT 1 FROM app_users WHERE email = :e"), {"e": email}
        ).first()
        if existing:
            raise HTTPException(
                status_code=409, detail="An account with that email already exists."
            )
        row = conn.execute(
            text(
                "INSERT INTO app_users (email, password_hash) VALUES (:e, :p) "
                "RETURNING id, email"
            ),
            {"e": email, "p": hash_password(password)},
        ).one()
    return {"id": row.id, "email": row.email}


def authenticate(email: str, password: str) -> dict:
    email = normalize_email(email)
    with direct_engine.connect() as conn:
        row = conn.execute(
            text("SELECT id, email, password_hash FROM app_users WHERE email = :e"),
            {"e": email},
        ).first()
    # Always run the hash so a missing account takes as long as a wrong password.
    stored = row.password_hash if row else DUMMY_HASH
    if not verify_password(password, stored) or row is None:
        raise HTTPException(status_code=401, detail="Wrong email or password.")
    return {"id": row.id, "email": row.email}


def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    with direct_engine.begin() as conn:
        conn.execute(text("DELETE FROM app_sessions WHERE expires_at < now()"))
        conn.execute(
            text(
                "INSERT INTO app_sessions (token_hash, user_id, expires_at) "
                f"VALUES (:h, :u, now() + interval '{SESSION_DAYS} days')"
            ),
            {"h": token_hash(token), "u": user_id},
        )
    return token


def delete_session(token: str) -> None:
    with direct_engine.begin() as conn:
        conn.execute(
            text("DELETE FROM app_sessions WHERE token_hash = :h"),
            {"h": token_hash(token)},
        )


def user_for_token(token: str) -> dict | None:
    with direct_engine.connect() as conn:
        row = conn.execute(
            text(
                "SELECT u.id, u.email FROM app_sessions s "
                "JOIN app_users u ON u.id = s.user_id "
                "WHERE s.token_hash = :h AND s.expires_at > now()"
            ),
            {"h": token_hash(token)},
        ).first()
    return {"id": row.id, "email": row.email} if row else None


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> dict:
    user = user_for_token(credentials.credentials) if credentials else None
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Not signed in.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
