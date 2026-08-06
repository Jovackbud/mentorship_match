# src/security.py
import hashlib
import secrets
import base64
import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from .config import get_settings
from .models import User
from .schemas import TokenData
from .database import get_db

import logging
from fastapi import Header, Cookie
logger = logging.getLogger("uvicorn.error")
settings = get_settings()

# --- Custom Password Hashing (No passlib/bcrypt) ---
def get_password_hash(password: str) -> str:
    """
    Hash a password using PBKDF2 with SHA-256.
    Format: salt$hash
    """
    # Generate a random salt (16 bytes = 32 hex characters)
    salt = secrets.token_hex(16)
    
    # Use PBKDF2 with SHA-256, 100,000 iterations
    password_bytes = password.encode('utf-8')
    salt_bytes = salt.encode('utf-8')
    
    hash_obj = hashlib.pbkdf2_hmac(
        'sha256',
        password_bytes,
        salt_bytes,
        100000  # Number of iterations - adjust based on your security needs
    )
    
    # Convert to base64 for storage
    hash_b64 = base64.b64encode(hash_obj).decode('utf-8')
    
    # Return salt + hash separated by $
    return f"{salt}${hash_b64}"

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.
    """
    # Split the stored hash into salt and hash
    parts = hashed_password.split('$')
    if len(parts) != 2:
        return False
    
    salt = parts[0]
    stored_hash_b64 = parts[1]
    
    # Hash the input password with the same salt
    password_bytes = plain_password.encode('utf-8')
    salt_bytes = salt.encode('utf-8')
    
    hash_obj = hashlib.pbkdf2_hmac(
        'sha256',
        password_bytes,
        salt_bytes,
        100000
    )
    hash_b64 = base64.b64encode(hash_obj).decode('utf-8')
    
    # Compare the hashes using constant-time comparison
    return secrets.compare_digest(hash_b64, stored_hash_b64)

# --- JWT Token Handling ---
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Creates a JWT access token."""
    settings = get_settings()
    secret_key = settings.SECRET_KEY
    algorithm = settings.ALGORITHM
    access_token_expire_minutes = settings.ACCESS_TOKEN_EXPIRE_MINUTES

    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=access_token_expire_minutes)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, secret_key, algorithm=algorithm)
    return encoded_jwt

def get_user(db: Session, username: str) -> Optional[User]:
    """Retrieves a user from the database by username."""
    return db.query(User).filter(User.username == username).first()

def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
    """Authenticates a user by username and password."""
    user = get_user(db, username)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user

def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    authorization: Optional[str] = Header(None),
    access_token_cookie: Optional[str] = Cookie(None),
) -> User:
    """
    Accepts either Authorization: Bearer <token> OR HttpOnly cookie 'access_token'.
    Prefers Authorization header (convenient for Swagger/tests), falls back to cookie.
    """
    settings = get_settings()
    secret_key = settings.SECRET_KEY
    algorithm = settings.ALGORITHM

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
    )

    token = None
    if authorization:
        if authorization.startswith("Bearer "):
            token = authorization.split(" ", 1)[1]

    if not token:
        token = access_token_cookie or request.cookies.get("access_token")

    if not token:
        raise credentials_exception

    try:
        payload = jwt.decode(token, secret_key, algorithms=[algorithm])
        username: Optional[str] = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username)
    except JWTError as e:
        logger.info("JWT decode failed: %s", e)
        raise credentials_exception

    user = get_user(db, token_data.username)
    if user is None:
        raise credentials_exception
    return user

def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user")
    return current_user