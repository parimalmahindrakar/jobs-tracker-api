from pydantic import BaseModel


class CountBucket(BaseModel):
    period: str
    count: int


class StatusBucket(BaseModel):
    period: str
    counts: dict[str, int]
