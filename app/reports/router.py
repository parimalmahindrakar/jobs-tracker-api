from fastapi import APIRouter, Depends, Query, Request
from fastapi_cache.decorator import cache

from app.auth.dependencies import require_permission
from app.reports.repository import ReportRepository
from app.reports.schema import CountBucket, StatusBucket
from app.utils.opensearch_client import client
from app.utils.limiter import limiter
from app.utils.cache import invalidate_jobs_cache, request_key_builder

router = APIRouter(prefix="/reports", tags=["reports"])

FORMATS = {"day": "yyyy-MM-dd", "hour": "yyyy-MM-dd'T'HH:00"}


def get_repo() -> ReportRepository:
    return ReportRepository(client)


@router.get(
    "/completed-jobs",
    response_model=list[CountBucket],
    dependencies=[Depends(require_permission("jobs:read"))]
)
@limiter.limit("30/minute")
@cache(expire=60, namespace="jobs", key_builder=request_key_builder)
async def completed_jobs(
    request: Request, 
    interval: str = Query("day", pattern="^(day|hour)$"),
    repo: ReportRepository = Depends(get_repo)
):
    return await repo.completed_per_hour_and_day(interval, FORMATS[interval])


@router.get(
    "/jobs-by-status",
    response_model=list[StatusBucket],
    dependencies=[Depends(require_permission("jobs:read"))]
)
@limiter.limit("30/minute")
@cache(expire=60, namespace="jobs", key_builder=request_key_builder)
async def jobs_by_status(
    request: Request,
    repo: ReportRepository = Depends(get_repo)
):
    return await repo.last_7_days_by_status()
