
from typing import Literal

import re

from pydantic import BaseModel, Field, field_validator, model_validator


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
    budget: int = Field(default=500, gt=0, le=100000)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def coordinate_pair(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Provide both latitude and longitude, or neither")
        return self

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

class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Enter a valid email address")
        return value


class SignupRequest(LoginRequest):
    profile: UserProfile
    address: str = Field(min_length=5, max_length=500)

    @field_validator("address")
    @classmethod
    def normalize_address(cls, value):
        value = value.strip()
        if len(value) < 5:
            raise ValueError("Enter a delivery address")
        return value
