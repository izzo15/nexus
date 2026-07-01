"""Nexus AI Assistant - Main application entry point."""

from app.env_setup import *   # absolute first line after docstring

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import api_router

app = FastAPI(
    title="Nexus AI Assistant",
    description="API for the Nexus AI Assistant with chat, task management, and text-to-speech capabilities.",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/", status_code=200)
async def root() -> dict:
    return {"message": "Welcome to Nexus AI Assistant API"}


@app.get("/health", status_code=200)
async def health_check() -> dict:
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)