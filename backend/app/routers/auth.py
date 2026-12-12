"""Authentication endpoints.

    POST /auth/login   email + password -> access token
    GET  /auth/me      who does this token belong to?
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.schemas import LoginRequest, Token, UserOut
from app.security import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=Token)
def login(credentials: LoginRequest, conn=Depends(get_db)):
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT id, hashed_password, is_active FROM users WHERE email = %s",
        (credentials.email,),
    )
    user = cursor.fetchone()
    cursor.close()

    # Always run a password check (against a dummy hash if the user doesn't
    # exist) and always return the same message, so attackers can't tell
    # "unknown email" from "wrong password".
    password_ok = verify_password(credentials.password, user["hashed_password"] if user else None)
    if not password_ok or not user["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    return Token(
        access_token=create_access_token(user["id"]),
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.get("/me", response_model=UserOut)
def read_current_user(user: dict = Depends(get_current_user)):
    return user
