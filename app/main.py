import uuid
import time

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler
from fastapi_cache import FastAPICache
from fastapi_cache.backends.inmemory import InMemoryBackend

from app.utils.opensearch_client import client
from app.customers.model import ensure_customers_index
from app.auth.model import ensure_users_index
from app.jobs.model import ensure_jobs_index
from app.customers.router import router as customers_router
from app.auth.router import router as auth_router, users_router
from app.jobs.router import router as jobs_router
from app.reports.router import router as reports_router
from app.utils.limiter import limiter
from app.utils.logger import get_logger, setup_logging

setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    FastAPICache.init(InMemoryBackend(), prefix="jobs-api")
    await ensure_customers_index(client)
    await ensure_users_index(client)
    await ensure_jobs_index(client)
    yield
    await client.close()


app = FastAPI(lifespan=lifespan)
app.include_router(customers_router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(jobs_router)
app.include_router(reports_router)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = uuid.uuid4().hex[:8]
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception(
            "request_id=%s %s %s failed", request_id, request.method, request.url.path
        )
        raise

    elapsed = (time.perf_counter() - start) * 1000
    logger.info(
        "request_id=%s %s %s %s %.1fms",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        elapsed,
    )
    response.headers["X-Request-ID"] = request_id
    return response
