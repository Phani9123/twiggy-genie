
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import (
    generate_token,
    hash_token,
    get_current_user,
)
from backend.app.models.entities import User, AuthToken
from backend.app.schemas.profile import UserProfile, TokenResponse


router = APIRouter(prefix="/api", tags=["Authentication"])


@router.post("/eval/token", response_model=TokenResponse)
def create_eval_token(
    profile: UserProfile,
    db: Session = Depends(get_db),
):
    user = User(**profile.model_dump())

    db.add(user)
    db.flush()

    token = generate_token()

    db.add(
        AuthToken(
            token_hash=hash_token(token),
            user_id=user.id,
        )
    )

    db.commit()

    return {"token": token}


@router.get("/profile")
def get_profile(user: User = Depends(get_current_user)):
    return {
        "id": user.id,
        "diet": user.diet,
        "allergens": user.allergens,
        "city": user.city,
        "budget": user.budget,
        "lat": user.lat,
        "lng": user.lng,
    }
