from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, field_validator, model_validator


class JobStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    ERROR = "ERROR"


TERMINAL_STATUSES = {JobStatus.COMPLETED, JobStatus.ERROR}


class JobFieldsList(BaseModel):
    total: int
    page: int
    size: int
    items: list[dict]


class Job(BaseModel):
    customer_id: str = Field(min_length=1)
    job_title: str = Field(min_length=1)
    description: str | None = None
    module: str = Field(min_length=1)
    submodule: str | None = None
    added_ts: datetime
    completion_ts: datetime | None = None
    duration: float | None = Field(default=None, ge=0)
    status: JobStatus
    error_description: str | None = None

    @field_validator("job_title", "module")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Value can't be blank")
        return v

    @field_validator("status", mode="before")
    @classmethod
    def normalize_status(cls, v):
        if isinstance(v, str):
            return v.strip().upper()
        return v

    @model_validator(mode="after")
    def validate_lifecycle(self):
        if self.status in TERMINAL_STATUSES and self.completion_ts is None:
            raise ValueError(f"completion_ts is required when status is {self.status.value}")

        if self.status == JobStatus.ERROR and not (
            self.error_description and self.error_description.strip()
        ):
            raise ValueError("error_description is required when status is ERROR")

        if self.completion_ts is None:
            self.duration = None
            return self

        seconds = (self.completion_ts - self.added_ts).total_seconds()
        if seconds < 0:
            raise ValueError("completion_ts must not be earlier than added_ts")

        self.duration = seconds
        return self


class JobOut(Job):
    job_id: str = Field(validation_alias="_id")


class JobList(BaseModel):
    total: int
    page: int
    size: int
    items: list[JobOut]
