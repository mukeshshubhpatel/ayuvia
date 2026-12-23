from fastapi import APIRouter, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError

from app.core.deps import DB, CurrentUser
from app.core.security import hash_password, verify_password
from app.models.audit import record_audit
from app.models.identity import ConsentRecord, OtpPurpose, PatientProfile, Role, User, UserRole, UserStatus
from app.modules.auth.schemas import (
    LoginRequest,
    OtpRequest,
    OtpSent,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserOut,
    VerifyOtpRequest,
    normalise_indian_mobile,
)
from app.modules.auth.service import consume_otp, issue_token, send_otp, user_out

router = APIRouter(prefix="/auth", tags=["auth"])

TERMS_VERSION = "2026-12"


@router.post("/register", response_model=OtpSent, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, db: DB) -> OtpSent:
    if not body.accept_terms:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You must accept the terms and privacy notice")

    existing = db.scalar(select(User).where(User.phone == body.phone))
    if existing and existing.phone_verified:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this mobile number already exists")
    if body.email and db.scalar(select(User).where(User.email == str(body.email).lower(), User.phone != body.phone)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")

    if existing:  # registered before but never verified the phone: let them start again
        user = existing
        user.full_name, user.email = body.full_name, str(body.email).lower() if body.email else None
        user.password_hash, user.preferred_language = hash_password(body.password), body.preferred_language
    else:
        user = User(
            full_name=body.full_name, phone=body.phone, email=str(body.email).lower() if body.email else None,
            password_hash=hash_password(body.password), preferred_language=body.preferred_language,
        )
        user.roles.append(UserRole(role=Role.patient.value))
        db.add(user)
        try:
            db.flush()
        except IntegrityError:
            db.rollback()
            raise HTTPException(status.HTTP_409_CONFLICT, "Account already exists") from None
        db.add(PatientProfile(user_id=user.id))

    db.add(ConsentRecord(user_id=user.id, purpose="terms_and_privacy", status="granted", version=TERMS_VERSION))
    record_audit(db, actor_id=user.id, action="user.register", resource_type="user", resource_id=user.id)
    sent = send_otp(db, body.phone, OtpPurpose.verify_phone.value)
    db.commit()
    return sent


@router.post("/request-otp", response_model=OtpSent)
def request_otp(body: OtpRequest, db: DB) -> OtpSent:
    user = db.scalar(select(User).where(User.phone == body.phone))
    if user is None:
        # Same answer whether or not the number is registered, so the endpoint
        # cannot be used to discover who has an account.
        return OtpSent(message="A verification code has been sent to your mobile number.", expires_in_seconds=600)
    sent = send_otp(db, body.phone, body.purpose.value)
    db.commit()
    return sent


@router.post("/verify-otp", response_model=TokenResponse)
def verify_otp(body: VerifyOtpRequest, db: DB) -> TokenResponse:
    consume_otp(db, body.phone, OtpPurpose.verify_phone.value, body.code)
    user = db.scalar(select(User).where(User.phone == body.phone))
    if user is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired code")
    user.phone_verified = True
    record_audit(db, actor_id=user.id, action="user.phone_verified", resource_type="user", resource_id=user.id)
    db.commit()
    return issue_token(user)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: DB) -> TokenResponse:
    ident = body.identifier.strip()
    try:
        phone = normalise_indian_mobile(ident)
    except ValueError:
        phone = None
    user = db.scalar(select(User).where(or_(User.phone == phone, User.email == ident.lower())))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect mobile number/email or password")
    if user.status == UserStatus.suspended.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account is suspended. Contact support.")
    if not user.phone_verified:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Verify your mobile number first")
    record_audit(db, actor_id=user.id, action="user.login", resource_type="user", resource_id=user.id)
    db.commit()
    return issue_token(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(user: CurrentUser, db: DB) -> None:
    """Signs out every device by invalidating all tokens issued so far."""
    user.token_version += 1
    record_audit(db, actor_id=user.id, action="user.logout", resource_type="user", resource_id=user.id)
    db.commit()


@router.post("/reset-password", response_model=TokenResponse)
def reset_password(body: ResetPasswordRequest, db: DB) -> TokenResponse:
    consume_otp(db, body.phone, OtpPurpose.reset_password.value, body.code)
    user = db.scalar(select(User).where(User.phone == body.phone))
    if user is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired code")
    user.password_hash = hash_password(body.new_password)
    user.phone_verified = True
    user.token_version += 1
    record_audit(db, actor_id=user.id, action="user.password_reset", resource_type="user", resource_id=user.id)
    db.commit()
    return issue_token(user)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> UserOut:
    return user_out(user)
