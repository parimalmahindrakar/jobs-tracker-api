from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator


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
    completion_ts: datetime
    duration: float | None = Field(default=None, ge=0)
    status: str = Field(min_length=1)
    error_description: str | None = None

    @field_validator("job_title", "module", "status")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Value can't be blank")
        return v

    @field_validator("status")
    @classmethod
    def upper_status(cls, v: str) -> str:
        return v.upper()

    @model_validator(mode="after")
    def compute_duration(self):
        if self.completion_ts is None:
            self.duration = None
            return self
        seconds = (self.completion_ts -  self.added_ts).total_seconds()
        if seconds < 0:
            raise ValueError("completion_ts should not be added before added")

        self.duration = seconds
        return self


class JobOut(Job):
    job_id: str = Field(validation_alias="_id")


class JobList(BaseModel):
    total: int
    page: int
    size: int
    items: list[JobOut]
