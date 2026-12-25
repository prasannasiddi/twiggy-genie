
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_current_user
from app.models.models import User
from app.schemas.auth import (
    EvalTokenRequest,
    SignupRequest,
    LoginRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import (
    hash_password,
    verify_password,
    create_access_token,
)


router = APIRouter(prefix="/api", tags=["Authentication"])


@router.post("/eval/token", response_model=TokenResponse)
def create_eval_token(
    payload: EvalTokenRequest,
    db: Session = Depends(get_db),
):
    """Create a fresh evaluation user and return its JWT."""

    user = User(
        id=str(uuid4()),
        name="Evaluation User",
        email=None,
        password_hash=None,
        diet=payload.diet,
        allergens=payload.allergens,
        city=payload.city,
        default_budget=payload.budget,
        latitude=payload.latitude,
        longitude=payload.longitude,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)

    return {"token": token}


@router.post(
    "/auth/signup",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def signup(
    payload: SignupRequest,
    db: Session = Depends(get_db),
):
    """Register a new user and return an access token."""

    existing_user = (
        db.query(User)
        .filter(User.email == str(payload.email).lower())
        .first()
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        id=str(uuid4()),
        name=payload.name.strip(),
        email=str(payload.email).lower(),
        password_hash=hash_password(payload.password),
        diet=payload.diet,
        allergens=payload.allergens,
        city=payload.city.strip(),
        address=payload.address,
        default_budget=payload.default_budget,
        latitude=payload.latitude,
        longitude=payload.longitude,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return {"token": create_access_token(user.id)}


@router.post("/auth/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
):
    """Verify credentials and return an access token."""

    user = (
        db.query(User)
        .filter(User.email == str(payload.email).lower())
        .first()
    )

    if (
        user is None
        or user.password_hash is None
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    return {"token": create_access_token(user.id)}


@router.get("/auth/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    """Return the profile belonging to the authenticated user."""

    return current_user
