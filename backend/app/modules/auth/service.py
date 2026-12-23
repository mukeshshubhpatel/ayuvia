import logging
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import as_utc, utcnow
from app.core.security import create_access_token, generate_otp, hash_otp, otp_matches
from app.models.identity import OtpCode, User
from app.modules.auth.schemas import OtpSent, TokenResponse, UserOut

log = logging.getLogger("aarogya.auth")


def user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id, full_name=user.full_name, email=user.email, phone=user.phone,
        preferred_language=user.preferred_language, phone_verified=user.phone_verified,
        status=user.status, roles=user.role_names,
    )


def issue_token(user: User) -> TokenResponse:
    s = get_settings()
    return TokenResponse(
        access_token=create_access_token(user.id, user.role_names, user.token_version),
        expires_in_seconds=s.access_token_minutes * 60,
        user=user_out(user),
    )


def send_otp(db: Session, phone: str, purpose: str) -> OtpSent:
    s = get_settings()
    hour_ago = utcnow() - timedelta(hours=1)
    sent_recently = db.scalar(
        select(func.count()).select_from(OtpCode).where(OtpCode.phone == phone, OtpCode.created_at >= hour_ago)
    )
    if sent_recently >= s.otp_max_sends_per_hour:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many codes requested. Try again in an hour.")

    # Any earlier unused code for this purpose stops working.
    for old in db.scalars(select(OtpCode).where(
        OtpCode.phone == phone, OtpCode.purpose == purpose, OtpCode.consumed_at.is_(None)
    )):
        old.consumed_at = utcnow()

    code = generate_otp()
    db.add(OtpCode(
        phone=phone, purpose=purpose, code_hash=hash_otp(phone, code),
        expires_at=utcnow() + timedelta(minutes=s.otp_ttl_minutes),
    ))
    db.flush()

    # TODO(sms): send through the SMS provider (DLT-registered template) here.
    expose = s.is_dev and s.dev_expose_otp
    if expose:
        log.info("DEV OTP for %s***%s (%s): %s", phone[:5], phone[-2:], purpose, code)
    return OtpSent(
        message="A verification code has been sent to your mobile number.",
        expires_in_seconds=s.otp_ttl_minutes * 60,
        dev_otp=code if expose else None,
    )


def consume_otp(db: Session, phone: str, purpose: str, code: str) -> None:
    """Check a code. Raises 400 on any failure, with one generic message."""
    s = get_settings()
    invalid = HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired code")
    otp = db.scalars(
        select(OtpCode)
        .where(OtpCode.phone == phone, OtpCode.purpose == purpose, OtpCode.consumed_at.is_(None))
        .order_by(OtpCode.created_at.desc())
        .limit(1)
    ).first()
    if otp is None or as_utc(otp.expires_at) < utcnow() or otp.attempts >= s.otp_max_attempts:
        raise invalid
    otp.attempts += 1
    if not otp_matches(phone, code, otp.code_hash):
        db.commit()  # keep the attempt count even though the request fails
        raise invalid
    otp.consumed_at = utcnow()
