
import os
from datetime import datetime, timezone

from bson import ObjectId
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.errors import DuplicateKeyError

from app.services.mongodb import get_database
from app.services.auth import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    UserResponse,
)

load_dotenv()

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer(auto_error=False)

TOKEN_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_MINUTES", "30"))


def public_user(user: dict) -> UserResponse:
    return UserResponse(
        id=str(user["_id"]),
        email=user["email"],
    )


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(payload: RegisterRequest):
    db = get_database()
    email = str(payload.email).strip().lower()

    try:
        result = db.users.insert_one({
            "email": email,
            "password_hash": hash_password(payload.password),
            "created_at": datetime.now(timezone.utc),
            "is_active": True,
        })
    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        )

    user = db.users.find_one({"_id": result.inserted_id})
    return public_user(user)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest):
    db = get_database()
    email = str(payload.email).strip().lower()

    user = db.users.find_one({"email": email})

    # Use the same public error for unknown email and incorrect password.
    if (
        not user
        or not user.get("is_active", False)
        or not verify_password(
            payload.password,
            user["password_hash"],
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(str(user["_id"]), user["email"])

    return TokenResponse(
        access_token=token,
        expires_in=TOKEN_MINUTES * 60,
        user=public_user(user),
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        claims = decode_access_token(credentials.credentials)
        user_id = claims["sub"]

        if not ObjectId.is_valid(user_id):
            raise ValueError("Invalid user ID")

        db = get_database()
        user = db.users.find_one({
            "_id": ObjectId(user_id),
            "is_active": True,
        })

        if not user:
            raise ValueError("Account not found")

        return user

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.get("/me", response_model=UserResponse)
def get_me(user: dict = Depends(get_current_user)):
    return public_user(user)


@router.post("/logout")
def logout(user: dict = Depends(get_current_user)):
    # JWT access tokens expire automatically.
    # Client must discard its token after logout.
    return {"message": "Logged out. Discard your access token."}
