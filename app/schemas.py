from pydantic import BaseModel, ConfigDict, Field


class RegisterIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=4, max_length=100)


class CustomerIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    customer_id: str = Field(min_length=1, max_length=50)
    customer_age: int | None = Field(default=None, ge=1, le=120)
    customer_gender: str | None = Field(default=None, max_length=20)
    customer_city: str | None = Field(default=None, max_length=100)
    customer_region: str | None = Field(default=None, max_length=100)
    customer_income: float | None = Field(default=None, ge=0)
    membership_tier: str | None = Field(default=None, max_length=50)


class CustomerOut(CustomerIn):
    model_config = ConfigDict(from_attributes=True)
    