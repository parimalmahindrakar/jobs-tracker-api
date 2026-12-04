from typing import Literal

from pydantic import BaseModel, Field, field_validator


class SignupRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=5, max_length=128)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, v: str) -> str:
        return v.strip().lower()


class TokenResponse(BaseModel):
    access_token: str


class RoleUpdate(BaseModel):
    role: Literal["staff", "admin"]
