# services/unified_service.py
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any
import openai
from google import genai
import anthropic
from app.database import get_db
from sqlalchemy.orm import Session
from app.models import User
from app.deps import get_current_user
from app import crud
from google.genai import types

router = APIRouter()

class UnifiedRequest(BaseModel):
    service: str
    provider: Optional[str] = None
    model: Optional[str] = None
    input_data: Dict[str, Any]

class ServiceRouter:
    def __init__(self):
        self.providers = {
            'google': self._handle_google,
            'openai': self._handle_openai,
            'anthropic': self._handle_anthropic,
            'xai': self._handle_xai
        }
    
    async def route_request(self, service: str, provider: str, model: str, 
                          input_data: dict, api_key: str):
        if provider not in self.providers:
            raise HTTPException(status_code=400, detail=f"Provider {provider} not supported")
        
        handler = self.providers[provider]
        return await handler(service, model, input_data, api_key)
    
    async def _handle_google(self, service: str, model: str, input_data: dict, api_key: str):
        client = genai.Client(api_key=api_key)
        
        if service == "textgen":
            contents = types.Content(parts=[types.Part(text=input_data.get("prompt", ""))])
            response = client.models.generate_content(model=model or "gemini-1", contents=contents)
            return response.candidates[0].content.parts[0].text
        
        elif service == "tts":
            # Google TTS implementation
            pass
        
        elif service == "stt":
            # Google STT implementation
            pass
    
    async def _handle_openai(self, service: str, model: str, input_data: dict, api_key: str):
        client = openai.AsyncOpenAI(api_key=api_key)
        
        if service == "textgen":
            response = await client.chat.completions.create(
                model=model or "gpt-4",
                messages=[{"role": "user", "content": input_data.get("prompt", "")}]
            )
            return response.choices[0].message.content
        
        elif service == "tts":
            # OpenAI TTS implementation
            pass
        
        elif service == "stt":
            # OpenAI Whisper implementation
            pass
    
    async def _handle_anthropic(self, service: str, model: str, input_data: dict, api_key: str):
        if service != "textgen":
            raise HTTPException(status_code=400, detail="Anthropic only supports text generation")
        
        client = anthropic.AsyncAnthropic(api_key=api_key)
        
        response = await client.messages.create(
            model=model or "claude-3-sonnet-20240229",
            max_tokens=1000,
            messages=[{"role": "user", "content": input_data.get("prompt", "")}]
        )
        return response.content[0].text
    
    async def _handle_xai(self, service: str, model: str, input_data: dict, api_key: str):
        # XAI (Grok) implementation
        if service != "textgen":
            raise HTTPException(status_code=400, detail="XAI only supports text generation")
        
        # Implement XAI API call
        pass

service_router = ServiceRouter()

@router.post("/unified")
async def unified_endpoint(request: UnifiedRequest, db: Session = Depends(get_db), 
                         user: User = Depends(get_current_user)):
    # Check user permissions
    if not crud.check_user_service_permission(db, user.id, request.service):
        raise HTTPException(status_code=403, detail="Service not allowed")
    
    # Get user's provider configuration
    user_provider = crud.get_user_provider_config(db, user.id, request.provider)
    if not user_provider or not user_provider.api_key:
        raise HTTPException(status_code=400, detail=f"API key for {request.provider} not configured")
    
    # Route the request
    try:
        result = await service_router.route_request(
            request.service, 
            request.provider, 
            request.model, 
            request.input_data, 
            user_provider.api_key
        )
        return {"result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Service error: {str(e)}")
