
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from backend.app.api.auth import router as auth_router
from backend.app.api.restaurants import router as restaurants_router
from backend.app.api.commerce import router as commerce_router
from backend.app.api.chat import router as chat_router

from backend.app.core.database import engine

app = FastAPI(
    title="Twiggy Genie Commerce API",
    description="AI-powered food ordering platform over MCP",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "name": "Twiggy Genie",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/health")
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "service": "twiggy-commerce-api",
            "database": "connected",
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        )

app.include_router(auth_router)
app.include_router(restaurants_router)
app.include_router(commerce_router)
app.include_router(chat_router)