from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)


DietType = Literal["veg", "jain", "eggetarian", "nonveg"]


class EvalTokenRequest(BaseModel):
    diet: DietType
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=2, max_length=100)
    budget: Decimal = Field(gt=0, le=100000)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, values):
        return sorted({value.strip().lower() for value in values if value.strip()})

    @field_validator("city")
    @classmethod
    def normalize_city(cls, value):
        return value.strip()


class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    diet: DietType
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=2, max_length=100)
    address: str | None = None
    default_budget: Decimal = Field(default=500, gt=0, le=100000)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, values):
        return sorted({value.strip().lower() for value in values if value.strip()})


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    token: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: str | None
    diet: str
    allergens: list[str]
    city: str
    address: str | None
    default_budget: Decimal
    latitude: float | None
    longitude: float | None