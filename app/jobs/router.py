from fastapi import APIRouter, Depends, HTTPException, Query, status, Request
from fastapi_cache.decorator import cache

from app.auth.dependencies import require_permission
from app.jobs.repository import JobRepository
from app.jobs.schema import Job, JobList, JobOut, JobFieldsList
from app.jobs.service import JobService, CustomerNotFound
from app.utils.opensearch_client import client
from app.customers.repository import CustomerRepository
from app.jobs.filters import parse_filters, parse_fields, parse_sort
from app.utils.limiter import limiter
from app.utils.cache import invalidate_jobs_cache, request_key_builder

router = APIRouter(prefix="/jobs", tags=["jobs"])


def get_service() -> JobService:
    return JobService(JobRepository(client), CustomerRepository(client))


@router.get(
    "",
    response_model=JobList | JobFieldsList,
    dependencies=[Depends(require_permission("jobs:read"))]
)
@limiter.limit("30/minute")
@cache(expire=60, namespace="jobs", key_builder=request_key_builder)
async def list_jobs(
    request: Request,
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    service: JobService = Depends(get_service)
):
    params = request.query_params.multi_items()
    in_list, not_in_list, range_list, text_list = parse_filters(params)
    fields = parse_fields(params)
    sort = parse_sort(params)

    return await service.search(in_list, not_in_list, range_list, text_list, fields, sort, page, size)


@router.get(
    "/{job_id}",
    response_model=JobOut,
    dependencies=[Depends(require_permission("jobs:read"))]
)
async def get_job(
    job_id: str,
    service: JobService = Depends(get_service)
):
    result = await service.get_by_id(job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Job not found")

    return result


@router.post(
    "",
    response_model=JobOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission("jobs:create"))]
)
async def create_job(
    job: Job,
    service: JobService = Depends(get_service)
):
    try:
        res = await service.create(job)
    except CustomerNotFound:
        raise HTTPException(status_code=404, detail="Customer not found")

    await invalidate_jobs_cache()
    return res

@router.put(
    "/{job_id}",
    response_model=JobOut, 
    dependencies=[Depends(require_permission("jobs:update"))]
)
async def update_job(
    job_id: str,
    job: Job,
    service: JobService = Depends(get_service)
):
    try:
        result = await service.update(job_id, job)
    except CustomerNotFound:
         raise HTTPException(status_code=404, detail="Customer not found")
    if result is None:
        raise HTTPException(status_code=404, detail="Job not found")
    await invalidate_jobs_cache()
    return result


@router.delete(
    "/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_permission("jobs:delete"))]
)
async def delete_job(
    job_id: str, 
    service: JobService = Depends(get_service)
):
    deleted = await service.delete(job_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Job not found")
    await invalidate_jobs_cache()
