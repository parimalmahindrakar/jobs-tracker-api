from opensearchpy import AsyncOpenSearch
from opensearchpy.exceptions import ConflictError, NotFoundError

from app.auth.model import USERS_INDEX


class UserAlreadyExists(Exception):
    pass


class UserRepository:
    def __init__(self, client: AsyncOpenSearch):
        self.client = client

    async def create(self, username: str, password_hash: str, role: str) -> str:
        try:
            res = await self.client.index(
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
        return res["_id"]

    async def set_role(self, user_id: str, role: str) -> bool:
        try:
            await self.client.update(
                index=USERS_INDEX,
                id=user_id,
                body={"doc": {"role": role}},
                refresh="wait_for",
            )
        except NotFoundError:
            return False
        return True

    async def get(self, username: str) -> dict | None:
        res = await self.client.search(
            index=USERS_INDEX,
            body={"query": {"term": {"username": username}}, "size": 1}
        )
        hits = res["hits"]['hits']
        if not hits:
            return None
        return hits[0]["_source"]
