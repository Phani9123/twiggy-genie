import asyncio
import json

from contextlib import suppress
from fastapi.responses import StreamingResponse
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
        result = await run_agent(
            user_id=user.id,
            token=credentials.credentials,
            message=request.message,
            profile=profile,
        )

        if not isinstance(result, dict):
            raise RuntimeError("Agent returned an invalid response")
        return result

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


@router.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    user: User = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
        )

    user_id = user.id
    token = credentials.credentials
    message = request.message

    profile = {
        "diet": user.diet,
        "allergens": user.allergens,
        "city": user.city,
        "budget": user.budget,
    }

    async def generate():

        queue = asyncio.Queue()

        async def emit(event):
            await queue.put(event)

        async def worker():
            try:
                await emit({
                    "type": "start",
                    "message": "Genie is processing your request",
                })

                result = await run_agent(
                    user_id=user_id,
                    token=token,
                    message=message,
                    profile=profile,
                    on_event=emit,
                )

                if not isinstance(result, dict):
                    raise RuntimeError("Agent returned an invalid response")

                await emit({
                    "type": "final",
                    "data": result,
                })

            except asyncio.CancelledError:
                raise

            except Exception as exc:
                logger.error(
                    "Streaming agent failed: %s",
                    type(exc).__name__,
                )

                await emit({
                    "type": "error",
                    "message": (
                        "Genie is temporarily unavailable. "
                        "Please check your cart before retrying."
                    ),
                })

            finally:
                await queue.put(None)

        task = asyncio.create_task(worker())

        try:
            while True:
                try:
                    event = await asyncio.wait_for(
                        queue.get(),
                        timeout=10,
                    )

                except asyncio.TimeoutError:
                    event = {"type": "heartbeat"}

                if event is None:
                    break

                yield json.dumps(
                    event,
                    ensure_ascii=False,
                    default=str,
                ) + "\n"

        finally:
            if not task.done():
                task.cancel()

            with suppress(asyncio.CancelledError):
                await task

    return StreamingResponse(
        generate(),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
        },
    )
