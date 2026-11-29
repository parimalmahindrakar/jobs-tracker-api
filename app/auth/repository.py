from opensearchpy import AsyncOpenSearch
from opensearchpy.exceptions import ConflictError, NotFoundError

from app.auth.model import USERS_INDEX


class UserAlreadyExists(Exception):
    pass


class UserRepository:
    def __init__(self, client: AsyncOpenSearch):
        self.client = client

    async def create(self, username: str, password_hash: str, role: str) -> None:
        try:
            await self.client.index(
                index=USERS_INDEX,
                body={
                    "username": username,
                    "password_hash": password_hash,
                    "role": role
                },
                op_type="create",
                refresh="wait_for" 
            )
        except ConflictError:
            raise UserAlreadyExists()

    async def get(self, username: str) -> dict | None:
        res = await self.client.search(
            index=USERS_INDEX,
            body={"query": {"term": {"username": username}}, "size": 1}
        )
        hits = res["hits"]['hits']
        if not hits:
            return None
        return hits[0]["_source"]
