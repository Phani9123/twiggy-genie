from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import (
    generate_token, hash_token, get_current_user, bearer_scheme,
    hash_password, verify_password,
)
from backend.app.models.entities import User, AuthToken, Account, OrderPreview
from backend.app.services.cart import lock_user
from backend.app.schemas.profile import UserProfile, TokenResponse, SignupRequest, LoginRequest

router = APIRouter(prefix="/api", tags=["Authentication"])


def issue_token(db, user_id):
    token = generate_token()
    db.add(AuthToken(token_hash=hash_token(token), user_id=user_id))
    db.commit()
    return {"token": token}


@router.post("/eval/token", response_model=TokenResponse)
def create_eval_token(profile: UserProfile, db: Session = Depends(get_db)):
    # The public evaluation contract deliberately creates a new isolated user.
    user = User(**profile.model_dump())
    db.add(user)
    db.flush()
    return issue_token(db, user.id)


@router.post("/auth/signup", response_model=TokenResponse, status_code=201)
def signup(request: SignupRequest, db: Session = Depends(get_db)):
    if db.get(Account, request.email):
        raise HTTPException(409, "Account already exists. Please log in.")
    user = User(**request.profile.model_dump())
    try:
        db.add(user)
        db.flush()
        db.add(Account(email=request.email, user_id=user.id,
                       password_hash=hash_password(request.password), address=request.address))
        return issue_token(db, user.id)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Account already exists. Please log in.")


@router.post("/auth/login", response_model=TokenResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    account = db.get(Account, request.email)
    if not account or not verify_password(request.password, account.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return issue_token(db, account.user_id)


@router.post("/auth/logout")
def logout(user: User = Depends(get_current_user),
           credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
           db: Session = Depends(get_db)):
    lock_user(db, user)
    db.execute(delete(OrderPreview).where(OrderPreview.user_id == user.id, OrderPreview.used.is_(False)))
    db.execute(delete(AuthToken).where(AuthToken.token_hash == hash_token(credentials.credentials),
                                       AuthToken.user_id == user.id))
    db.commit()
    return {"success": True}


@router.get("/profile")
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    account = db.scalar(select(Account).where(Account.user_id == user.id))
    return {
        "id": user.id, "diet": user.diet, "allergens": user.allergens,
        "city": user.city, "budget": user.budget, "lat": user.lat, "lng": user.lng,
        "address": account.address if account else None,
    }
