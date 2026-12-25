from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.guardrails.rules import normalise_allergen

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

DIET_ALIASES = {
    "vegetarian": "veg",
    "non-veg": "nonveg",
    "non_veg": "nonveg",
    "non-vegetarian": "nonveg",
}


class ProfileFields(BaseModel):
    name: str = Field(default="", max_length=100)
    city: str = Field(default="", max_length=100)
    address: str = Field(default="", max_length=255)
    diet: Diet = "veg"
    allergens: list[str] = []
    budget: int = Field(default=500, ge=0)

    @field_validator("name", "city", "address")
    @classmethod
    def strip_text(cls, v: str) -> str:
        return v.strip()

    @field_validator("diet", mode="before")
    @classmethod
    def normalise_diet(cls, v):
        if isinstance(v, str):
            v = v.strip().lower()
            return DIET_ALIASES.get(v, v)
        return v

    @field_validator("allergens")
    @classmethod
    def clean_allergens(cls, v: list[str]) -> list[str]:
        return sorted({normalise_allergen(a) for a in v if a.strip()})


def _check_bcrypt_length(v: str) -> str:
    # bcrypt only accepts up to 72 bytes
    if len(v.encode()) > 72:
        raise ValueError("Password must be at most 72 bytes long")
    return v


class SignupIn(ProfileFields):
    email: str = Field(pattern=EMAIL_PATTERN, max_length=255)
    password: str = Field(min_length=8)

    @field_validator("email", mode="before")
    @classmethod
    def normalise_email(cls, v):
        return v.strip().lower() if isinstance(v, str) else v

    @field_validator("password")
    @classmethod
    def password_length(cls, v: str) -> str:
        return _check_bcrypt_length(v)


class LoginIn(BaseModel):
    email: str
    password: str


class EvalProfile(ProfileFields):
    pass
