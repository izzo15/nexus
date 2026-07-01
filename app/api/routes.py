"""API routes configuration."""

from fastapi import APIRouter

api_router = APIRouter()

from app.api.v1.router import router

api_router.include_router(router, prefix="/v1")
