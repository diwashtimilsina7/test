# app/services/tts.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from google import genai
from google.genai import types
import wave
import io
import base64

router = APIRouter()

class TTSRequest(BaseModel):
    text: str
    speakers: dict = {
        "Speaker1": "Kore",
        "Speaker2": "Puck"
    }

def parse_conversation(text: str):
    segments = []
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        if ":" in line:
            speaker, content = line.split(":", 1)
            segments.append(types.Part(text=f"{speaker}: {content.strip()}"))
    if not segments:
        segments.append(types.Part(text=text))
    return segments

def generate_tts(text: str, speakers: dict, api_key: str) -> bytes:
    print(f"[DEBUG] Using Google TTS API key: {api_key}")  # Add this line for debugging
    if not text.strip():
        raise ValueError("Text cannot be empty")

    client = genai.Client(api_key=api_key)
    parts = parse_conversation(text)
    contents = types.Content(parts=parts)

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash-preview-tts",
            contents=contents,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    multi_speaker_voice_config=types.MultiSpeakerVoiceConfig(
                        speaker_voice_configs=[
                            types.SpeakerVoiceConfig(
                                speaker=speaker,
                                voice_config=types.VoiceConfig(
                                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                        voice_name=voice
                                    )
                                )
                            )
                            for speaker, voice in speakers.items()
                        ]
                    )
                )
            )
        )
        candidate = response.candidates[0]
        audio_part = candidate.content.parts[0]
        return audio_part.inline_data.data

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS generation failed: {str(e)}")

@router.post("/generate")
def tts_endpoint(request: TTSRequest, api_key: str):
    """
    Direct endpoint: returns Base64-encoded WAV audio for frontend.
    """
    pcm_data = generate_tts(request.text, request.speakers, api_key)

    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(pcm_data)
    buffer.seek(0)

    # Encode WAV to Base64
    audio_base64 = base64.b64encode(buffer.read()).decode("utf-8")
    return {"audio_bytes": audio_base64}
