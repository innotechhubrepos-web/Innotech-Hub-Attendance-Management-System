from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.core.database import get_db

# Password hashing context: use argon2 for new passwords
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

# JWT Bearer token scheme
security = HTTPBearer()


def hash_password(password: str) -> str:
    """Hash a password using argon2."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.
    Supports both argon2 and bcrypt hashes for backward compatibility with existing database.
    """
    # Try argon2 first (new passwords)
    if hashed_password.startswith('$argon2'):
        try:
            return pwd_context.verify(plain_password, hashed_password)
        except Exception:
            return False
    
    # Fall back to bcrypt for existing hashes in database
    if hashed_password.startswith('$2'):
        try:
            import bcrypt as bcrypt_lib
            # bcrypt.checkpw expects bytes
            return bcrypt_lib.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
        except Exception:
            return False
    
    # Unknown hash format
    return False


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRATION_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> dict:
    """Decode and verify a JWT token."""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
):
    """
    Get the current authenticated user from JWT token.
    
    M24: Checks JWT revocation timestamp to ensure token is still valid.
    """
    from uuid import UUID
    from app.models.user import User
    
    token = credentials.credentials
    payload = decode_access_token(token)
    
    user_id_str: str = payload.get("sub")
    if user_id_str is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials"
        )
    
    # M24: Get token issued-at timestamp
    token_iat = payload.get("iat")
    
    # Convert string to UUID for SQLAlchemy
    try:
        user_id = UUID(user_id_str)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user ID format"
        )
    
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    # M24: Check if JWT has been revoked
    if user.jwt_revoked_at and token_iat:
        token_issued_time = datetime.fromtimestamp(token_iat, tz=timezone.utc)
        # Ensure jwt_revoked_at is offset-aware
        revoked_at = user.jwt_revoked_at
        if revoked_at.tzinfo is None:
            revoked_at = revoked_at.replace(tzinfo=timezone.utc)
        if token_issued_time < revoked_at:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "code": "TOKEN_REVOKED",
                    "message": "This token has been revoked. Please login again."
                }
            )
    
    # M24: Check if account is locked
    if user.account_locked_until:
        now = datetime.now(timezone.utc)
        # Ensure account_locked_until is offset-aware
        locked_until = user.account_locked_until
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if locked_until > now:
            remaining_minutes = int((locked_until - now).total_seconds() / 60)
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail={
                    "code": "ACCOUNT_LOCKED",
                    "message": f"Account is temporarily locked. Try again in {remaining_minutes} minutes."
                }
            )
    
    return user


async def require_admin(current_user = Depends(get_current_user)):
    """Require that the current user is an admin."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return current_user


async def require_member(current_user = Depends(get_current_user)):
    """Require that the current user is a member."""
    if current_user.role != "member":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Member privileges required"
        )
    return current_user
