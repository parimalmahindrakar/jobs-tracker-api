from hashlib import sha256

from fastapi import Request
from slowapi import Limiter


def client_key(request: Request) -> str:
    auth = request.headers["Authorization"]
    return sha256(auth.encode()).hexdigest()


limiter = Limiter(key_func=client_key)
