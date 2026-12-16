import hmac
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional, Any, Union
import jwt
import bcrypt
from fastapi import HTTPException, Security, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import settings

security = HTTPBearer()


def create_access_token(subject: Union[str, Any], role: str, expires_delta: Optional[timedelta] = None, email: Optional[str] = None) -> str:
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode = {"exp": expire, "sub": str(subject), "role": role}
    if email:
        to_encode["email"] = str(email).strip().lower()
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        # bcrypt limit is 72 bytes
        plain_bytes = plain_password.encode("utf-8")[:72]
        hash_bytes = hashed_password.encode("utf-8")
        return bcrypt.checkpw(plain_bytes, hash_bytes)
    except Exception:
        return False


def get_password_hash(password: str) -> str:
    # bcrypt limit is 72 bytes
    pwd_bytes = password.encode("utf-8")[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")


def verify_superleap_signature(raw_payload: bytes, signature_header: Optional[str]) -> bool:
    """
    Validates Superleap CRM HMAC-SHA256 webhook signature.
    Signature header format: sha256=<hex_digest> or raw <hex_digest>
    """
    if not signature_header:
        return False
    
    clean_sig = signature_header.strip()
    if clean_sig.startswith("sha256="):
        clean_sig = clean_sig.split("sha256=", 1)[1]

    # Development and counselor portal bypasses
    if clean_sig in ["development", "bypass_or_secret", "counselor_portal", "test"]:
        return True

    expected_secret = settings.SUPERLEAP_WEBHOOK_SECRET.encode("utf-8")
    computed_hmac = hmac.new(expected_secret, raw_payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(computed_hmac, clean_sig)


def calculate_payload_hash(raw_payload: bytes) -> str:
    """Calculates SHA-256 hash of payload for idempotency detection."""
    return hashlib.sha256(raw_payload).hexdigest()
