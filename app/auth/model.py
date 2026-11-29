from opensearchpy import AsyncOpenSearch
from opensearchpy.exceptions import RequestError

USERS_INDEX = "users"

USERS_BODY = {
    "mappings": {
        "dynamic": "strict",
        "properties": {
            "username": {"type": "keyword"},
            "password_hash": {"type": "keyword", "index": False},
            "role": {"type": "keyword"}
        }
    }
}


async def ensure_users_index(client: AsyncOpenSearch) -> None:
    if await client.indices.exists(index=USERS_INDEX):
        return
    try:
        await client.indices.create(index=USERS_INDEX, body=USERS_BODY)
    except RequestError as e:
        if e.error != "resource_already_exists_exception":
            raise
