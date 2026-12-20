import json

from fastapi_cache import FastAPICache


CUSTOMER_TTL = 300


def request_key_builder(
    func, namespace: str = "", *, request=None, response=None, args=None, kwargs=None
) -> str:
    return f"{namespace}:{request.method}:{request.url.path}?{request.url.query}"


def customer_key(customer_id: str) -> str:
    return f"{FastAPICache.get_prefix()}:customer:{customer_id}"


async def customer_is_cached(customer_id: str) -> bool:
    backend = FastAPICache.get_backend()
    return await backend.get(customer_key(customer_id)) is not None


async def cache_customer(customer_id: str) -> None:
    backend = FastAPICache.get_backend()
    await backend.set(customer_key(customer_id), b"1", CUSTOMER_TTL)


async def forget_customer(customer_id: str) -> None:
    backend = FastAPICache.get_backend()
    await backend.clear(key=customer_key(customer_id))


async def get_cached_customer(customer_id: str) -> dict | None:
    raw = await FastAPICache.get_backend().get(customer_key(customer_id))
    return json.loads(raw) if raw is not None else None


async def cache_customer(customer_id: str, doc: dict) -> None:
    await FastAPICache.get_backend().set(
        customer_key(customer_id), json.dumps(doc).encode(), CUSTOMER_TTL
    )
