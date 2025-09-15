# app/services/stt.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()  # <-- this is required

class STTRequest(BaseModel):
    audio_bytes: bytes

@router.post("/generate")
def stt_endpoint(request: STTRequest, api_key: str):
    # Implement your STT logic here
    result_text = "transcribed text from audio"  # placeholder
    return {"text": result_text}
