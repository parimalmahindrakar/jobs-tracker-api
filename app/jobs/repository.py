from opensearchpy import AsyncOpenSearch

from app.jobs.model import JOBS_INDEX


class JobRepository:
    def __init__(self, client: AsyncOpenSearch):
        self.client = client

    async def create(self, customer_id: str, doc: dict) -> str:
        res = await self.client.index(
            index=JOBS_INDEX,
            body={**doc, "customer_id": customer_id},
            refresh="wait_for"
        )
        return res["_id"]

    async def get_by_id(self, customer_id: str, job_id: str) -> dict | None:
        res = await self.client.search(
            index=JOBS_INDEX,
            body={
                "query": {
                    "bool": {
                        "filter": [
                            {"ids": {"values": [job_id]}},
                            {"term": {"customer_id": customer_id}}
                        ]
                    }
                },
                "size": 1
            }
        )
        hits = res["hits"]["hits"]
        if not hits:
            return None
        return {**hits[0]["_source"],  "_id": hits[0]["_id"]}

    async def list_by_customer(
        self,
        customer_id: str,
        in_list: dict[str, list],
        not_in_list: dict[str, list],
        range_list: dict[str, dict],
        page: int,
        size: int
    ) -> tuple[int, list[dict]]:
        filters = [{"term": {"customer_id": customer_id}}]
        filters += [{"terms": {field: value}} for field, value in in_list.items()]
        filters += [{"range": {field: ops}} for field, ops in range_list.items()]
        must_not = [{"terms": {field: value}} for field, value in not_in_list.items()]
        res = await self.client.search(
            index=JOBS_INDEX,
            body={
                "query": {"bool": {"filter": filters, "must_not": must_not}},
                "from": (page - 1) * size,
                "size": size,
                "track_total_hits": True,

            }
        )
        total = res["hits"]["total"]["value"]
        items = [{**hit["_source"], "_id": hit["_id"]} for hit in res["hits"]["hits"]]
        return total, items

    async def replace(self, customer_id: str, job_id: str, doc: dict) -> bool:
        if await self.get_by_id(customer_id, job_id) is None:
            return False
        await self.client.index(
            index=JOBS_INDEX,
            id=job_id,
            body={**doc, "customer_id": customer_id},
            refresh="wait_for"
        )
        return True

    async def delete(self, customer_id: str, job_id: str) -> bool:
        if await self.get_by_id(customer_id, job_id) is None:
            return False
        await self.client.delete(
            index=JOBS_INDEX,
            id=job_id,
            refresh="wait_for"
        )
        return True

    async def delete_by_customer(self, customer_id: str) -> int:
        res = await self.client.delete_by_query(
            index=JOBS_INDEX,
            body={"query": {"term": {"customer_id": customer_id}}},
            refresh=True
        )
        return res["deleted"]
