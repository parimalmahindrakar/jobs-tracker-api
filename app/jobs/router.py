from fastapi import APIRouter, Depends, HTTPException, Query, status, Request

from app.auth.dependencies import require_permission, get_current_user
from app.jobs.repository import JobRepository
from app.jobs.schema import Job, JobList, JobOut
from app.jobs.service import JobService
from app.utils.opensearch_client import client
from app.customers.repository import CustomerRepository
from app.jobs.filters import parse_filters

router = APIRouter(prefix="/customers/{customer_id}/jobs", tags=["jobs"])


def get_service() -> JobService:
    return JobService(JobRepository(client))


async def valid_customer(customer_id: str):
    if await CustomerRepository(client).get_by_id(customer_id) is None:
        raise HTTPException(status_code=404, detail="Customer not found")


@router.get(
    "",
    response_model=JobList,
    dependencies=[Depends(require_permission("jobs:read"))]
)
async def list_jobs(
    customer_id: str,
    request: Request,
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    service: JobService = Depends(get_service)
):
    in_list, not_in_list, range_list = parse_filters(request.query_params.multi_items())
    return await service.list_by_customer(customer_id, in_list, not_in_list, range_list, page, size)


@router.get(
    "/{job_id}",
    response_model=JobOut,
    dependencies=[Depends(require_permission("jobs:read"))]
)
async def get_job(
    customer_id: str,
    job_id: str,
    service: JobService = Depends(get_service)
):
    result = await service.get_by_id(customer_id, job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Job not found")

    return result


@router.post(
    "",
    response_model=JobOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission("jobs:create")), Depends(valid_customer)]
)
async def create_job(
    customer_id: str,
    job: Job,
    service: JobService = Depends(get_service)
):
    return await service.create(customer_id, job)


@router.put(
    "/{job_id}",
    response_model=JobOut, 
    dependencies=[Depends(require_permission("jobs:update")), Depends(valid_customer)]
)
async def update_job(
    customer_id: str, 
    job_id: str,
    job: Job,
    service: JobService = Depends(get_service)
):
    result = await service.update(customer_id, job_id, job)
    if result is None:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return result


@router.delete(
    "/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_permission("jobs:delete")), Depends(valid_customer)]
)
async def delete_job(
    customer_id: str, 
    job_id: str, 
    service: JobService = Depends(get_service)
):
    deleted = await service.delete(customer_id, job_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Job not found")
