
from typing import Literal

from pydantic import BaseModel, Field, field_validator


CITIES = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "mumbai": "Mumbai",
    "delhi": "Delhi",
    "hyderabad": "Hyderabad",
    "chennai": "Chennai",
    "pune": "Pune",
}


class UserProfile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: int = Field(default=500, gt=0)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)

    @field_validator("city")
    @classmethod
    def validate_city(cls, value):
        city = CITIES.get(value.strip().lower())

        if not city:
            raise ValueError("Unsupported delivery city")

        return city

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, values):
        return sorted({
            value.strip().lower()
            for value in values
            if value.strip()
        })


class TokenResponse(BaseModel):
    token: str
