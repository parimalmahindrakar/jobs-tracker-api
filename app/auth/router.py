from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.auth.repository import UserAlreadyExists, UserRepository
from app.auth.dependencies import require_permission
from app.auth.schema import RoleUpdate, SignupRequest, TokenResponse
from app.utils.security import create_access_token
from app.auth.service import AuthService
from app.utils.opensearch_client import client

router = APIRouter(prefix="/auth", tags=["auth"])
users_router = APIRouter(prefix="/users", tags=["users"])


def get_auth_service() -> AuthService:
    return AuthService(UserRepository(client))


@router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup(
    body: SignupRequest,
    service: AuthService = Depends(get_auth_service)
):
    try:
        user_id = await service.signup(body.username, body.password)
    except UserAlreadyExists:
        raise HTTPException(status_code=409, detail="Username already taken")
    return {"user_id": user_id, "username": body.username, "role": "staff"}


@users_router.patch(
    "/{user_id}",
    dependencies=[Depends(require_permission("users:manage"))],
)
async def update_user(
    user_id: str,
    body: RoleUpdate,
    service: AuthService = Depends(get_auth_service),
):
    if not await service.set_role(user_id, body.role):
        raise HTTPException(status_code=404, detail="User not found")
    return {"user_id": user_id, "role": body.role}


@router.post("/login", response_model=TokenResponse)
async def login(
    form: OAuth2PasswordRequestForm = Depends(),
    service: AuthService = Depends(get_auth_service)
):
    user = await service.authenticate(form.username.strip().lower(), form.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    token = create_access_token(user["username"], user["role"])
    return TokenResponse(access_token=token)
