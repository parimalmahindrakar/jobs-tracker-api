from app.customers.repository import CustomerRepository, CustomerAlreadyExists
from app.customers.schema import Customer, CustomerList, CustomerOut
from app.jobs.repository import JobRepository
from app.utils.logger import get_logger
from app.utils.cache import forget_customer, cache_customer, get_cached_customer

logger = get_logger(__name__)


class CustomerService:
    def __init__(self, repo: CustomerRepository, job_repo: JobRepository):
        self.repo = repo
        self.job_repo = job_repo

    async def create(self, customer: Customer) -> CustomerOut:
        doc = customer.model_dump()
        if await self.repo.email_exists(doc["email"]):
            raise CustomerAlreadyExists()

        customer_id = await self.repo.create(doc)
        return CustomerOut.model_validate({**doc, "_id": customer_id})

    async def get_by_id(self, customer_id: str) -> CustomerOut | None:
        doc = await get_cached_customer(customer_id)
        if doc is None:
            doc = await self.repo.get_by_id(customer_id)
            if doc is None:
                return None
            await cache_customer(customer_id, doc)
        return CustomerOut.model_validate(doc)

    async def list_all(self, page: int, size: int) -> CustomerList:
        total, docs = await self.repo.list_all(page, size)
        return CustomerList(
            total=total,
            page=page,
            size=size,
            items=[CustomerOut.model_validate(doc) for doc in docs],
        )

    async def update(self, customer_id: str, customer: Customer) -> CustomerOut | None:
        doc = customer.model_dump()
        if await self.repo.email_exists(doc["email"], exclude_id=customer_id):
            raise CustomerAlreadyExists()
        if not await self.repo.replace(customer_id, doc):
            return None
        await forget_customer(customer_id)
        return CustomerOut.model_validate({**doc, "_id": customer_id})

    async def delete_by_id(self, customer_id: str) -> bool:
        if not await self.repo.delete_customer(customer_id):
            return False
        await forget_customer(customer_id)
        removed = await self.job_repo.delete_by_customer(customer_id)
        logger.info(
            "customer deleted customer_id=%s jobs_removed=%s", customer_id, removed
        )
        return True
