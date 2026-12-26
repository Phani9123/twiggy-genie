
import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)
from pydantic import BaseModel, Field

from backend.app.core.security import get_current_user
from backend.app.models.entities import User
from backend.app.agent.orchestrator import run_agent


router = APIRouter(
    prefix="/api",
    tags=["Genie AI Chat"],
)

bearer = HTTPBearer(auto_error=False)

logger = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=4000,
    )


@router.post("/chat")
async def chat(
    request: ChatRequest,
    user: User = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
        )

    profile = {
        "diet": user.diet,
        "allergens": user.allergens,
        "city": user.city,
        "budget": user.budget,
    }

    try:
        return await run_agent(
            user_id=user.id,
            token=credentials.credentials,
            message=request.message,
            profile=profile,
        )

    except Exception as exc:
        logger.exception(
            "Agent request failed: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "AI agent temporarily unavailable. "
                "Check backend logs."
            ),
        ) from exc
