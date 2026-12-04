from app.auth.repository import UserRepository, UserAlreadyExists
from app.utils.security import hash_password, verify_password, DUMMY_HASH


class AuthService:
    def __init__(self, repo: UserRepository):
        self.repo = repo

    async def signup(self, username: str, password: str) -> str:
        if await self.repo.get(username) is not None:
            raise UserAlreadyExists()
        return await self.repo.create(username, hash_password(password), "staff")

    async def set_role(self, user_id: str, role: str) -> bool:
        return await self.repo.set_role(user_id, role)

    async def authenticate(self, username: str, password: str) -> dict | None:
        user = await self.repo.get(username)
        stored_hash = user["password_hash"] if user else DUMMY_HASH
        valid = verify_password(password, stored_hash)
        if user is None or not valid:
            return None
        return {"username": username, "role": user["role"]}
