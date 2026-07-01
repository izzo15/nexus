"""Text-to-Speech API endpoints."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.core.tts import tts_service

router = APIRouter()


@router.get("/status")
async def get_tts_status():
    """Get TTS service status and available backends."""
    return {
        "available": tts_service.is_available(),
        "backends": tts_service.get_available_backends()
    }


@router.post("/synthesize")
async def synthesize_text(text: str):
    """
    Convert text to speech.

    Returns audio in WAV format as bytes.
    """
    if not text:
        raise HTTPException(status_code=400, detail="Text is required")

    audio_bytes = tts_service.synthesize_to_bytes(text)
    if audio_bytes is None:
        raise HTTPException(
            status_code=503,
            detail="TTS service not available"
        )

    return Response(
        content=audio_bytes,
        media_type="audio/wav",
        headers={"Content-Disposition": "attachment; filename=speech.wav"}
    )


@router.post("/synthesize/file")
async def synthesize_to_file(text: str, output_path: str = "speech.wav"):
    """
    Convert text to speech and save to file.

    Returns success status and output path.
    """
    if not text:
        raise HTTPException(status_code=400, detail="Text is required")

    success = tts_service.synthesize_to_file(text, output_path)
    if not success:
        raise HTTPException(
            status_code=503,
            detail="TTS service not available"
        )

    return {"success": True, "output_path": output_path}