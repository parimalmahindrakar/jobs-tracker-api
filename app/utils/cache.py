from fastapi_cache import FastAPICache


def request_key_builder(
    func, namespace: str = "", *, request=None, response=None, args=None, kwargs=None
) -> str:
    return f"{namespace}:{request.method}:{request.url.path}?{request.url.query}"


async def invalidate_jobs_cache() -> None:
    await FastAPICache.clear(namespace="jobs")
