from opensearchpy import AsyncOpenSearch

from app.jobs.model import JOBS_INDEX


class JobRepository:
    def __init__(self, client: AsyncOpenSearch):
        self.client = client

    async def create(self, doc: dict) -> str:
        res = await self.client.index(
            index=JOBS_INDEX,
            body=doc,
            refresh="wait_for"
        )
        return res["_id"]

    async def get_by_id(self, job_id: str) -> dict | None:
        res = await self.client.search(
            index=JOBS_INDEX,
            body={
                "query": {
                    "bool": {
                        "filter": [
                            {"ids": {"values": [job_id]}},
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

    async def search(
        self,
        in_list: dict[str, list],
        not_in_list: dict[str, list],
        range_list: dict[str, dict],
        text_list: dict[str, str],
        fields: list[str] | None,
        sort: list[dict],
        page: int,
        size: int
    ) -> tuple[int, list[dict]]:
        filters = [{"terms": {field: value}} for field, value in in_list.items()]
        filters += [{"range": {field: ops}} for field, ops in range_list.items()]
        filters += [  
            {"match": {field: {"query": value, "operator": "and"}}}
            for field, value in text_list.items()
        ]
        must_not = [{"terms": {field: value}} for field, value in not_in_list.items()]
        source_fields = [f for f in fields if f != "job_id"] if fields else None
        res = await self.client.search(
            index=JOBS_INDEX,
            body={
                "query": {"bool": {"filter": filters, "must_not": must_not}},
                "sort": sort,
                "from": (page - 1) * size,
                "size": size,
                "track_total_hits": True,

            }
        )
        total = res["hits"]["total"]["value"]
        hits = res["hits"]["hits"]
        if fields is None:
            items = [{**hit["_source"], "_id": hit["_id"]} for hit in res["hits"]["hits"]]
        else:
            items = []
            for hit in hits:
                source = hit.get("_source", {})
                item = {f: source.get(f) for f in fields if f != "job_id"}
                if "job_id" in fields:
                    item["job_id"] = hit["_id"]

                items.append(item)
        return total, items

    async def replace(self, job_id: str, doc: dict) -> bool:
        if await self.get_by_id(job_id) is None:
            return False
        await self.client.index(
            index=JOBS_INDEX,
            id=job_id,
            body={**doc},
            refresh="wait_for"
        )
        return True

    async def delete(self, job_id: str) -> bool:
        if await self.get_by_id(job_id) is None:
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
