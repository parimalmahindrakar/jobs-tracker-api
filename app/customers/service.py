from app.customers.repository import CustomerRepository, CustomerAlreadyExists
from app.customers.schema import Customer, CustomerList, CustomerOut


class CustomerService:
    def __init__(self, repo: CustomerRepository):
        self.repo = repo

    async def create(self, customer: Customer) -> CustomerOut:
        doc = customer.model_dump()
        if await self.repo.email_exists(doc["email"]):
            raise CustomerAlreadyExists()

        customer_id = await self.repo.create(doc)
        return CustomerOut.model_validate({**doc, "_id": customer_id})

    async def get_by_id(self, customer_id: str) -> CustomerOut | None:
        doc = await self.repo.get_by_id(customer_id)
        if doc is None:
            return None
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
        return CustomerOut.model_validate({**doc, "_id": customer_id})

    async def delete_by_id(self, customer_id: str) -> bool:
        return await self.repo.delete_customer(customer_id)
