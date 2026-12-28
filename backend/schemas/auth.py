"""Authentication and User Profile Pydantic schemas."""

from datetime import datetime
import re
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class UserRegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: Optional[str] = Field(default=None, max_length=128)
    preferred_currency: str = Field(default="INR", min_length=3, max_length=10)
    budget_preference: Optional[float] = Field(default=None, ge=0)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Password cannot be blank.")
        if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
            raise ValueError("Password must contain at least one letter and one number.")
        return value

    @model_validator(mode="after")
    def validate_confirm_password(self):
        if self.confirm_password is not None and self.password != self.confirm_password:
            raise ValueError("Password and Confirm Password do not match.")
        return self


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)
    remember_me: bool = False


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    preferred_currency: Optional[str] = Field(default=None, min_length=3, max_length=10)
    budget_preference: Optional[float] = Field(default=None, ge=0)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: str
    preferred_currency: str
    budget_preference: Optional[float] = None
    is_active: bool
    created_at: datetime


class GuestDataTransferSummary(BaseModel):
    wishlist_transferred: int = 0
    price_alerts_transferred: int = 0
    notifications_transferred: int = 0
    chat_sessions_transferred: int = 0

    @property
    def total(self) -> int:
        return (
            self.wishlist_transferred
            + self.price_alerts_transferred
            + self.notifications_transferred
            + self.chat_sessions_transferred
        )


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int = 1440
    user: UserResponse
    guest_data_transferred: Optional[GuestDataTransferSummary] = None
