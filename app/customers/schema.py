from pydantic import BaseModel, EmailStr, Field, field_validator


class Customer(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    country: str = Field(min_length=2, max_length=3)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name cannot be blank")
        return v

    @field_validator("country")
    @classmethod
    def upper_country(cls, v: str) -> str:
        v = v.strip().upper()
        if not v.isalpha():
            raise ValueError("country must be atleast 2 letters and atmost 3 letters")
        return v


class CustomerOut(Customer):
    customer_id: str = Field(validation_alias="_id")


class CustomerList(BaseModel):
    total: int
    page: int
    size: int
    items: list[CustomerOut]