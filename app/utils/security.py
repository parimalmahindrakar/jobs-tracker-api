from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.utils.config import settings

password_hasher = PasswordHash.recommended()

DUMMY_HASH = password_hasher.hash("dummy_password_fortiming")

PERMISSIONS = {
    "admin": [
        "customers:read",
        "customers:create",
        "customers:update",
        "customers:delete",
        "jobs:read",
        "jobs:create",
        "jobs:update",
        "jobs:delete",
        "users:manage",
    ],
    "staff":["customers:read", "jobs:read"]
}


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hasher.verify(password, hashed)


def create_access_token(username: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "sub": username,
        "role": role,
        "permissions": PERMISSIONS[role],
        "exp": expire
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
