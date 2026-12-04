from opensearchpy import AsyncOpenSearch
from opensearchpy.exceptions import ConflictError, NotFoundError

from app.customers.model import CUSTOMERS_INDEX


class CustomerAlreadyExists(Exception):
    pass


class CustomerRepository:
    def __init__(self, client: AsyncOpenSearch):
        self.client = client

    async def create(self, doc: dict) -> str:
        try:
            res = await self.client.index(
                index=CUSTOMERS_INDEX,
                body=doc,
                op_type="create",
                refresh="wait_for",
            )
        except ConflictError:
            raise CustomerAlreadyExists()
        return res["_id"]

    async def find_ids_by_name(self, name: str, limit: int = 1000) -> list[str]:
        res = await self.client.search(
            index=CUSTOMERS_INDEX,
            body={
                "query": {"match": {"name": {"query": name, "operator": "and"}}},
                "_source": False,
                "size": limit,
            },
        )
        return [hit["_id"] for hit in res["hits"]["hits"]]

    async def find_ids_by_country(self, country: str, limit: int = 1000) -> list[str]:
            res = await self.client.search(
                index=CUSTOMERS_INDEX,
                body={
                    "query": {"match": {"country": {"query": country, "operator": "and"}}},
                    "_source": False,
                    "size": limit,
                },
            )
            return [hit["_id"] for hit in res["hits"]["hits"]]

    async def email_exists(self, email: str, exclude_id: str | None = None) -> bool:
        query: dict = {"bool": {"filter": [{"term": {"email": email}}]}}
        if exclude_id is not None:
            query["bool"]["must_not"] = [{"ids": {"values": [exclude_id]}}]
        res = await self.client.count(
            index=CUSTOMERS_INDEX,
            body={"query": query}
        )
        return res["count"] > 0

    async def replace(self, customer_id: str, doc: dict) -> bool:
        if await self.get_by_id(customer_id) is None:
            return False
        await self.client.index(
            index=CUSTOMERS_INDEX,
            id=customer_id,
            body=doc,
            refresh="wait_for",
        )
        return True
    
    async def get_by_id(self, customer_id: str) -> dict | None:
        try:
            res = await self.client.get(index=CUSTOMERS_INDEX, id=customer_id)
        except NotFoundError:
            return None
        return {**res["_source"], "_id": res["_id"]}

    async def list_all(self, page: int, size: int) -> tuple[int, list[dict]]:
        res = await self.client.search(
            index=CUSTOMERS_INDEX,
            body={
                "query": {"match_all": {}},
                "sort": [{"name.keyword": "asc"}],
                "from": (page - 1) * size,
                "size": size,
                "track_total_hits": True,
            },
        )
        total = res["hits"]["total"]["value"]
        items = [{**hit["_source"], "_id": hit["_id"]} for hit in res["hits"]["hits"]]
        return total, items

    async def delete_customer(self, customer_id: str) -> bool:
        try:
            await self.client.delete(
                index=CUSTOMERS_INDEX,
                id=customer_id,
                refresh="wait_for"
            )
        except NotFoundError:
            return False
        return True
