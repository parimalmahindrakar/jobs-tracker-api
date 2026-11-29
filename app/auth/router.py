from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.auth.repository import UserAlreadyExists, UserRepository
from app.auth.schema import SignupRequest, TokenResponse
from app.utils.security import create_access_token
from app.auth.service import AuthService
from app.utils.opensearch_client import client

router = APIRouter(prefix="/auth", tags=["auth"])


def get_auth_service() -> AuthService:
    return AuthService(UserRepository(client))


@router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup(
    body: SignupRequest,
    service: AuthService = Depends(get_auth_service)
):
    try:
        await service.signup(body.username, body.password)
    except UserAlreadyExists:
        raise HTTPException(status_code=409, detail="Username already taken")
    return {"username": body.username, "role": "admin"}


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
