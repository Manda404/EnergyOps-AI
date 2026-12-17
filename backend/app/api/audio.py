"""Transcription of short voice notes without retaining the audio."""

import requests
from fastapi import APIRouter, Depends, HTTPException, UploadFile

from backend.app.core.settings import Settings, get_settings

audio_router = APIRouter()
FORMATS = {"audio/webm": "webm", "audio/mp4": "m4a", "audio/ogg": "ogg"}
LIMIT = 5 * 1024 * 1024


@audio_router.post("/api/v1/audio/transcriptions")
def transcribe(file: UploadFile, settings: Settings = Depends(get_settings)) -> dict[str, str]:
    key = settings.groq_api_key
    if not key:
        raise HTTPException(503, "Dictée non configurée.")
    mime = (file.content_type or "").split(";")[0].lower()
    if mime not in FORMATS:
        raise HTTPException(415, "Format audio incompatible.")
    data = file.file.read(LIMIT + 1)
    if not data:
        raise HTTPException(400, "Enregistrement vide.")
    if len(data) > LIMIT:
        raise HTTPException(413, "Enregistrement trop volumineux (5 Mo maximum).")
    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {key.get_secret_value()}"},
            files={"file": (f"voice.{FORMATS[mime]}", data, mime)},
            data={"model": settings.groq_whisper_model, "language": "fr"},
            timeout=30,
            allow_redirects=False,
        )
        response.raise_for_status()
        text = response.json()["text"].strip()
    except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(502, "Transcription indisponible. Réessayez.") from None
    if not text:
        raise HTTPException(422, "Aucune parole détectée.")
    return {"text": text}
