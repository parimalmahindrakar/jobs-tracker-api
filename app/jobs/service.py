from app.jobs.repository import JobRepository
from app.jobs.schema import JobOut, Job, JobList


class JobService:
    def __init__(self, repo: JobRepository):
        self.repo = repo

    async def create(self, customer_id: str, job: Job):
        doc = job.model_dump(mode="json", exclude={"customer_id"})
        job_id = await self.repo.create(customer_id, doc)
        return JobOut.model_validate({**doc, "customer_id": customer_id, "_id": job_id})

    async def get_by_id(self, customer_id: str, job_id: str) -> JobOut | None:
        doc = await self.repo.get_by_id(customer_id, job_id)
        if doc is None:
            return None
        return JobOut.model_validate(doc)

    async def list_by_customer(
        self, 
        customer_id: str, 
        in_list: dict[str, list], 
        not_in_list: dict[str, list], 
        range_list: dict[str, dict],
        page: int, size: int
    ) -> JobList:
        total, docs = await self.repo.list_by_customer(customer_id, in_list, not_in_list, range_list, page, size)
        return JobList(
            total=total,
            page=page,
            size=size,
            items=[JobOut.model_validate(doc) for doc in docs]
        )

    async def update(self, customer_id: str, job_id: str, job: Job) -> JobOut | None:
        doc = job.model_dump(mode="json", exclude={"customer_id"})
        if not await self.repo.replace(customer_id, job_id, doc):
            return None
        return JobOut.model_validate({**doc, "customer_id": customer_id, "_id": job_id})
    
    async def delete(self, customer_id: str, job_id: str) -> bool:
        return await self.repo.delete(customer_id, job_id)
