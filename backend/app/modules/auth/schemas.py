import re
import uuid
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.identity import OtpPurpose

_PHONE = re.compile(r"^\+91[6-9]\d{9}$")


def normalise_indian_mobile(value: str) -> str:
    """Accept 98xxxxxxxx, 098xxxxxxxx, 91 98xxxxxxxx or +91-98xxx xxxxx; store as +9198xxxxxxxx."""
    digits = re.sub(r"\D", "", value)
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    phone = f"+91{digits}"
    if not _PHONE.match(phone):
        raise ValueError("Enter a valid 10-digit Indian mobile number")
    return phone


def check_password_strength(value: str) -> str:
    if len(value) < 8:
        raise ValueError("Password must be at least 8 characters")
    if not (re.search(r"[A-Za-z]", value) and re.search(r"\d", value)):
        raise ValueError("Password must contain letters and numbers")
    return value


class PhoneMixin(BaseModel):
    phone: str

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        return normalise_indian_mobile(v)


class RegisterRequest(PhoneMixin):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr | None = None
    password: str = Field(max_length=128)
    preferred_language: Literal["en", "hi"] = "en"
    accept_terms: bool = Field(description="Must be true: consent to the terms and privacy notice")

    @field_validator("password")
    @classmethod
    def _pw(cls, v: str) -> str:
        return check_password_strength(v)

    @field_validator("full_name")
    @classmethod
    def _name(cls, v: str) -> str:
        return " ".join(v.split())


class OtpRequest(PhoneMixin):
    purpose: OtpPurpose = OtpPurpose.verify_phone


class OtpSent(BaseModel):
    message: str
    expires_in_seconds: int
    dev_otp: str | None = Field(None, description="Development builds only, until an SMS provider is connected")


class VerifyOtpRequest(PhoneMixin):
    code: str = Field(pattern=r"^\d{4,8}$")


class LoginRequest(BaseModel):
    identifier: str = Field(description="Mobile number or email")
    password: str = Field(max_length=128)


class ResetPasswordRequest(VerifyOtpRequest):
    new_password: str = Field(max_length=128)

    @field_validator("new_password")
    @classmethod
    def _pw(cls, v: str) -> str:
        return check_password_strength(v)


class UserOut(BaseModel):
    id: uuid.UUID
    full_name: str
    email: str | None
    phone: str
    preferred_language: str
    phone_verified: bool
    status: str
    roles: list[str]


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_seconds: int
    user: UserOut
