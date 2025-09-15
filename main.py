from fastapi import FastAPI, Depends, HTTPException, Header, Response
from sqlalchemy.orm import Session
from app import models, schemas, crud, database
from app.admin import router as admin_router
from app.services import tts, stt, textgen
from fastapi.middleware.cors import CORSMiddleware
import io
import wave
from app.users import router as user_router


# Create database tables
models.Base.metadata.create_all(bind=database.engine)

# Initialize FastAPI app
app = FastAPI(title="AI Wrapper API")

# Middleware, CORS, etc.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Or restrict to your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(admin_router)
app.include_router(tts.router, prefix="/services/tts")
app.include_router(stt.router, prefix="/services/stt")
app.include_router(textgen.router, prefix="/services/textgen")
app.include_router(user_router, prefix="/users")

# Unified AI wrapper endpoint with multi-provider support
@app.post("/ai-wrapper")
async def ai_wrapper(req: schemas.AIRequest, authorization: str = Header(...), 
                   db: Session = Depends(database.get_db)):
    api_key = authorization.replace("Bearer ", "")
    user = crud.get_user_by_api_key(db, api_key)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid API key")

    # Check if user has permission for requested service
    if not crud.check_user_service_permission(db, user.id, req.service):
        raise HTTPException(status_code=403, detail="Service not allowed for this user")

    # Get provider from request or use Google as default
    provider = req.input_data.get("provider", "google")
    
    # Check if user has configured this provider
    user_provider = crud.get_user_provider_config(db, user.id, provider)
    if not user_provider or not user_provider.api_key:
        raise HTTPException(status_code=400, detail=f"API key for {provider} not configured")

    # Use the unified service router
    try:
        from app.services.unified_service import service_router
        result = await service_router.route_request(
            req.service,
            provider,
            req.input_data.get("model"),
            req.input_data,
            user_provider.api_key
        )
        
        # Handle TTS audio response specifically
        if req.service == "tts" and isinstance(result, bytes):
            buffer = io.BytesIO()
            with wave.open(buffer, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(24000)
                wf.writeframes(result)
            buffer.seek(0)
            return Response(content=buffer.read(), media_type="audio/wav")
        
        return {"service": req.service, "provider": provider, "result": result}
    
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except ImportError:
        # Fallback to legacy Google implementation if unified service not available
        return await handle_google_fallback(req, db, user)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Service error: {str(e)}")

async def handle_google_fallback(req: schemas.AIRequest, db: Session, user: models.User):
    """Fallback to legacy Google implementation if unified service is not configured"""
    # Get user's Google API key from legacy UserService table
    user_service = crud.get_user_service_by_name(db, user.id, req.service)
    if not user_service:
        raise HTTPException(status_code=400, detail="Google API key not configured for this service")

    # Route to proper legacy service function
    if req.service == "tts":
        pcm_data = tts.generate_tts(
            req.input_data.get("text", ""),
            req.input_data.get("speakers", {}),
            api_key=user_service.api_key
        )

        # Convert PCM to WAV in-memory
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(24000)
            wf.writeframes(pcm_data)
        buffer.seek(0)

        # Return WAV audio directly
        return Response(content=buffer.read(), media_type="audio/wav")

    elif req.service == "stt":
        result = stt.generate_audio_text(req.input_data.get("audio_bytes"), api_key=user_service.api_key)
        return {"service": req.service, "provider": "google", "result": result}

    elif req.service in ["textgen", "text-generation"]:
        result = textgen.generate_text(req.input_data.get("prompt", ""), api_key=user_service.api_key)
        return {"service": req.service, "provider": "google", "result": result}

    else:
        raise HTTPException(status_code=400, detail="Service not implemented")

# Include the unified service router if available
try:
    from app.services.unified_service import router as unified_router
    app.include_router(unified_router, prefix="/services")
    print("Multi-provider unified service enabled")
except ImportError as e:
    print(f"Unified service router not available - using fallback mode: {e}")