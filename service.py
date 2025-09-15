# app/services.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from .deps import get_current_user
from .models import UserService

router = APIRouter()

@router.post("/tts")
def tts_endpoint(text: str, user=Depends(get_current_user)):
    # Check if user has TTS service assigned
    if not any(us.service.name.lower() == "tts" for us in user.permissions):
        return {"error": "TTS service not assigned"}
    
    # Here goes your TTS processing
    audio_url = f"Generated audio for: {text}"
    return {"result": audio_url}

@router.post("/stt")
def stt_endpoint(audio_data: str, user=Depends(get_current_user)):
    if not any(us.service.name.lower() == "stt" for us in user.permissions):
        return {"error": "STT service not assigned"}
    
    # Here goes your STT processing
    text = f"Transcribed text from audio: {audio_data}"
    return {"result": text}

@router.post("/textgen")
def textgen_endpoint(prompt: str, user=Depends(get_current_user)):
    if not any(us.service.name.lower() == "textgen" for us in user.permissions):
        return {"error": "TextGen service not assigned"}
    
    # Here goes your text generation processing
    generated_text = f"Generated text from prompt: {prompt}"
    return {"result": generated_text}
