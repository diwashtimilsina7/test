# app/services/textgen.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from google import genai
from google.genai import types
import os

router = APIRouter()

# Request model
class TextGenRequest(BaseModel):
    prompt: str
    model: str = "gemini-1"  

# Function to generate text
def generate_text(prompt: str, api_key: str, model: str = "gemini-1") -> str:
    if not prompt.strip():
        raise ValueError("Prompt cannot be empty")

    client = genai.Client(api_key=api_key)  # pass user's API key
    contents = types.Content(parts=[types.Part(text=prompt)])

    response = client.models.generate_content(
        model=model,
        contents=contents,
    )

    candidate = response.candidates[0]
    # Return plain text from response
    return candidate.content.parts[0].text

# Router endpoint
@router.post("/generate")
def textgen_endpoint(request: TextGenRequest, api_key: str):
    try:
        result_text = generate_text(request.prompt, api_key, request.model)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"generated_text": result_text}
