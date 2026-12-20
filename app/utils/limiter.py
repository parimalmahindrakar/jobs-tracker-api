import jwt

from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.utils.config import settings



def client_key(request: Request) -> str:
    token = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
        return f"user:{payload['sub']}"
    except Exception:
        return f"ip:{get_remote_address(request)}"


limiter = Limiter(key_func=client_key) # add headers_enabled as True for sending parameters 
