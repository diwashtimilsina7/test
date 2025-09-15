from fastapi import APIRouter, Depends, HTTPException
from .deps import get_current_user
from .service import tts, stt, textgen

router = APIRouter()

@router.post("/tts")
def tts_endpoint(text: str, user=Depends(get_current_user)):
    if not any(us.service.name.lower() == "tts" for us in user.permissions):
        raise HTTPException(status_code=403, detail="TTS service not assigned")
    audio_url = tts.generate_speech(text)
    return {"result": audio_url}

@router.post("/stt")
def stt_endpoint(audio_data: str, user=Depends(get_current_user)):
    if not any(us.service.name.lower() == "stt" for us in user.permissions):
        raise HTTPException(status_code=403, detail="STT service not assigned")
    text = stt.transcribe_audio(audio_data)
    return {"result": text}

@router.post("/textgen")
def textgen_endpoint(prompt: str, user=Depends(get_current_user)):
    if not any(us.service.name.lower() == "textgen" for us in user.permissions):
        raise HTTPException(status_code=403, detail="TextGen service not assigned")
    generated_text = textgen.generate_text(prompt)
    return {"result": generated_text}
