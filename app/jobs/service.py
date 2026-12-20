from app.jobs.repository import JobRepository
from app.customers.repository import CustomerRepository
from app.jobs.schema import JobOut, Job, JobList, JobFieldsList
from app.utils.logger import get_logger
from app.utils.cache import get_cached_customer, cache_customer

logger = get_logger(__name__)


class CustomerNotFound(Exception):
    pass


class JobService:
    def __init__(self, repo: JobRepository, customer_repo: CustomerRepository):
        self.repo = repo
        self.customer_repo = customer_repo

    async def ensure_customer(self, customer_id: str) -> None:
        if await get_cached_customer(customer_id) is not None:
            return 
        doc = await self.customer_repo.get_by_id(customer_id)
        if doc is None:
            logger.error(f"customer not found, customer_id={customer_id}")
            raise CustomerNotFound()
        await cache_customer(customer_id, doc)

    async def create(self, job: Job):
        await self.ensure_customer(job.customer_id)
        doc = job.model_dump(mode="json")
        job_id = await self.repo.create(doc)
        logger.info(f"Job created job_id={job_id}")
        return JobOut.model_validate({**doc, "_id": job_id})

    async def get_by_id(self, job_id: str) -> JobOut | None:
        doc = await self.repo.get_by_id(job_id)
        if doc is None:
            return None
        return JobOut.model_validate(doc)

    async def search(
        self, 
        in_list: dict[str, list], 
        not_in_list: dict[str, list], 
        range_list: dict[str, dict],
        text_list: dict[str, str],
        fields: list[str] | None,
        sort: list[dict],
        page: int, size: int
    ) -> JobList | JobFieldsList:
        name = text_list.pop("customer_name", None)
        country = text_list.pop("country", None)
        if name is not None or country is not None:
            ids = None
            if name is not None:
                ids = set(await self.customer_repo.find_ids_by_name(name))

            if country is not None:
                by_country = set(await self.customer_repo.find_ids_by_country(country))
                ids = by_country if ids is None else ids & by_country       
            
            wanted = in_list.get("customer_id")
            if wanted:
                ids = ids & set(wanted)
            if not ids:
                return self.empty_result(fields, page, size)
            in_list["customer_id"] = list(ids)
        total, docs = await self.repo.search(in_list, not_in_list, range_list, text_list, fields, sort, page, size)
        if fields is not None:
            return JobFieldsList(total=total, page=page, size=size, items=docs)
        return JobList(
            total=total,
            page=page,
            size=size,
            items=[JobOut.model_validate(doc) for doc in docs]
        )

    async def update(self, job_id: str, job: Job) -> JobOut | None:
        await self.ensure_customer(job.customer_id)
        doc = job.model_dump(mode="json")
        if not await self.repo.replace(job_id, doc):
            logger.warning("job not found for update job_id=%s", job_id)
            return None
        return JobOut.model_validate({**doc, "_id": job_id})
    
    async def delete(self, job_id: str) -> bool:
        deleted = await self.repo.delete(job_id)
        if deleted:
            logger.info("job deleted job_id=%s", job_id)
        else:
            logger.warning("job not found for delete job_id=%s", job_id)
        return deleted 

    def empty_result(
        self, fields: list[str] | None, page: int, size: int
    ) -> JobList | JobFieldsList:
        if fields is not None:
            return JobFieldsList(total=0, page=page, size=size, items=[])
        return JobList(total=0, page=page, size=size, items=[])
