from opensearchpy import AsyncOpenSearch
from opensearchpy.exceptions import RequestError

CUSTOMERS_INDEX = "customers"

CUSTOMERS_BODY = {
    "mappings": {
        "dynamic": "strict",
        "properties": {
            "name": {
                "type": "text",
                "fields": {"keyword": {"type": "keyword"}},
            },
            "email": {"type": "keyword"},
            "country": {"type": "keyword"},
        },
    },
}


async def ensure_customers_index(client: AsyncOpenSearch) -> None:
    if await client.indices.exists(index=CUSTOMERS_INDEX):
        return
    try:
        await client.indices.create(index=CUSTOMERS_INDEX, body=CUSTOMERS_BODY)
    except RequestError as e:
        if e.error != "resource_already_exists_exception":
            raise
