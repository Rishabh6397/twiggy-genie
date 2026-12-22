from typing import Literal

from pydantic import BaseModel, Field, field_validator

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]


class ProfileFields(BaseModel):
    name: str = ""
    city: str = ""
    address: str = ""
    diet: Diet = "veg"
    allergens: list[str] = []
    budget: int = Field(default=500, ge=0)

    @field_validator("allergens")
    @classmethod
    def clean_allergens(cls, v: list[str]) -> list[str]:
        return sorted({a.strip().lower() for a in v if a.strip()})


class SignupIn(ProfileFields):
    email: str
    password: str = Field(min_length=8)


class LoginIn(BaseModel):
    email: str
    password: str


class EvalProfile(ProfileFields):
    pass