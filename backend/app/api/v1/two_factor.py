"""Two-Factor Authentication: TOTP + Email OTP."""
import secrets, string
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.core.database import get_db
from app.models.two_factor import TwoFactorAuth, OTPCode
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/2fa", tags=["2fa"])


def _generate_otp(length: int = 6) -> str:
    return "".join(secrets.choice(string.digits) for _ in range(length))


@router.get("/status")
async def get_2fa_status(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    tfa = (await db.execute(select(TwoFactorAuth).where(TwoFactorAuth.user_id == current_user.id))).scalar_one_or_none()
    return {"enabled": bool(tfa and tfa.is_enabled), "method": tfa.method if tfa else None}


@router.post("/setup/totp")
async def setup_totp(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    import pyotp
    secret = pyotp.random_base32()
    tfa = (await db.execute(select(TwoFactorAuth).where(TwoFactorAuth.user_id == current_user.id))).scalar_one_or_none()
    if tfa:
        tfa.secret = secret
        tfa.method = "totp"
        tfa.is_enabled = 0
    else:
        tfa = TwoFactorAuth(user_id=current_user.id, secret=secret, method="totp")
        db.add(tfa)
    await db.commit()
    totp = pyotp.TOTP(secret)
    uri = totp.provisioning_uri(name=current_user.email, issuer_name="Tharamac CRM")
    return {"secret": secret, "otpauth_uri": uri, "qr_hint": "Use Google Authenticator or Authy to scan the QR code"}


class TOTPVerify(BaseModel):
    code: str


@router.post("/setup/totp/verify")
async def verify_totp_setup(body: TOTPVerify, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    import pyotp
    tfa = (await db.execute(select(TwoFactorAuth).where(TwoFactorAuth.user_id == current_user.id))).scalar_one_or_none()
    if not tfa:
        raise HTTPException(status_code=400, detail={"code": "NOT_SETUP", "message": "2FA not set up"})
    totp = pyotp.TOTP(tfa.secret)
    if not totp.verify(body.code, valid_window=1):
        raise HTTPException(status_code=400, detail={"code": "INVALID_CODE", "message": "Invalid TOTP code"})
    tfa.is_enabled = 1
    await db.commit()
    return {"message": "2FA enabled successfully"}


@router.post("/disable")
async def disable_2fa(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    tfa = (await db.execute(select(TwoFactorAuth).where(TwoFactorAuth.user_id == current_user.id))).scalar_one_or_none()
    if tfa:
        tfa.is_enabled = 0
        await db.commit()
    return {"message": "2FA disabled"}


@router.post("/send-otp")
async def send_email_otp(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    code = _generate_otp()
    expires = datetime.now(timezone.utc) + timedelta(minutes=10)
    otp = OTPCode(user_id=current_user.id, code=code, purpose="2fa", expires_at=expires)
    db.add(otp)
    await db.commit()
    from app.tasks.email_sender import send_email
    send_email(current_user.email, "Your Tharamac CRM OTP", f"<p>Your OTP is: <strong>{code}</strong>. Valid for 10 minutes.</p>")
    return {"message": f"OTP sent to {current_user.email}"}


class OTPVerify(BaseModel):
    code: str


@router.post("/verify-otp")
async def verify_otp(body: OTPVerify, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    now = datetime.now(timezone.utc)
    otp = (await db.execute(
        select(OTPCode).where(OTPCode.user_id == current_user.id, OTPCode.code == body.code, OTPCode.purpose == "2fa", OTPCode.is_used == 0, OTPCode.expires_at > now).order_by(OTPCode.created_at.desc())
    )).scalar_one_or_none()
    if not otp:
        raise HTTPException(status_code=400, detail={"code": "INVALID_OTP", "message": "Invalid or expired OTP"})
    otp.is_used = 1
    await db.commit()
    return {"message": "OTP verified", "valid": True}
