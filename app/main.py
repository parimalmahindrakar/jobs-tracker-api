from contextlib import asynccontextmanager
from fastapi import FastAPI
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

from app.utils.opensearch_client import client
from app.customers.model import ensure_customers_index
from app.auth.model import ensure_users_index
from app.jobs.model import ensure_jobs_index
from app.customers.router import router as customers_router
from app.auth.router import router as auth_router
from app.jobs.router import router as jobs_router
from app.reports.router import router as reports_router
from app.utils.limiter import limiter

@asynccontextmanager
async def lifespan(app: FastAPI):
    await ensure_customers_index(client)
    await ensure_users_index(client)
    await ensure_jobs_index(client)
    yield
    await client.close()


app = FastAPI(lifespan=lifespan)
app.include_router(customers_router)
app.include_router(auth_router)
app.include_router(jobs_router)
app.include_router(reports_router)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
