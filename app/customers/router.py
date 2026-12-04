from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.customers.repository import CustomerAlreadyExists, CustomerRepository
from app.customers.schema import Customer, CustomerList, CustomerOut
from app.customers.service import CustomerService
from app.jobs.repository import JobRepository
from app.utils.cache import invalidate_jobs_cache
from app.utils.opensearch_client import client
from app.auth.dependencies import require_permission


router = APIRouter(prefix="/customers", tags=["customers"])


def get_service() -> CustomerService:
    return CustomerService(CustomerRepository(client), JobRepository(client))


@router.get(
    "/{customer_id}", 
    response_model=CustomerOut,
    dependencies=[Depends(require_permission("customers:read"))],
)
async def get_customer(
    customer_id: str,
    service: CustomerService = Depends(get_service),
):
    result = await service.get_by_id(customer_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return result


@router.get(
    "", 
    response_model=CustomerList, 
    dependencies=[Depends(require_permission("customers:read"))]
)
async def list_customers(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    service: CustomerService = Depends(get_service),
):
    return await service.list_all(page, size)


@router.post(
    "", 
    response_model=CustomerOut, 
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission("customers:create"))]
)
async def create_customer(
    customer: Customer,
    service: CustomerService = Depends(get_service),
):
    try:
        return await service.create(customer)
    except CustomerAlreadyExists:
        raise HTTPException(status_code=409, detail="Customer already exists")


@router.put(
    "/{customer_id}",
    response_model=CustomerOut,
    dependencies=[Depends(require_permission("customers:update"))]
)
async def update_customer(
    customer_id: str,
    customer: Customer,
    service: CustomerService = Depends(get_service),
):
    try:
        result = await service.update(customer_id, customer)
    except CustomerAlreadyExists:
        raise HTTPException(status_code=409, detail="Customer already exists")
    if result is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    await invalidate_jobs_cache()
    return result


@router.delete(
    "/{customer_id}", 
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_permission("customers:delete"))]
)
async def delete_customer(
    customer_id: str,
    service: CustomerService = Depends(get_service),
):
    deleted = await service.delete_by_id(customer_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Customer not found")
    await invalidate_jobs_cache()
