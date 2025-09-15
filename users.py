# app/user.py
from fastapi import APIRouter, Depends, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app import models, database
import secrets
from passlib.context import CryptContext
from typing import Optional
import uuid
from datetime import datetime, timedelta
from app import crud

router = APIRouter(prefix="", tags=["User"])
templates = Jinja2Templates(directory="app/templates")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Utilities
def hash_password(password: str):
    return pwd_context.hash(password)

def verify_password(password: str, hashed: str):
    return pwd_context.verify(password, hashed)

def get_user_api_keys(user_id: int, db: Session):
    user_services = db.query(models.UserService).filter(models.UserService.user_id == user_id).all()
    return {us.service_id: us.api_key for us in user_services}


# ------------------- HTML Pages -------------------
@router.get("/signup", response_class=HTMLResponse)
def signup_page(request: Request):
    return templates.TemplateResponse("signup.html", {"request": request})


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@router.get("/dashboard/{user_id}", response_class=HTMLResponse)
def user_dashboard(user_id: int, request: Request, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        return HTMLResponse("User not found", status_code=404)

    tts_service = db.query(models.UserService).filter_by(user_id=user_id, service_id=1).first()
    stt_service = db.query(models.UserService).filter_by(user_id=user_id, service_id=2).first()
    textgen_service = db.query(models.UserService).filter_by(user_id=user_id, service_id=3).first()

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "username": user.username,
            "has_purchased": user.has_purchased,
            "bearer_token": user.bearer_token,
            "user_id": user.id,
            "tts_api_key": tts_service.api_key if tts_service else "",
            "stt_api_key": stt_service.api_key if stt_service else "",
            "textgen_api_key": textgen_service.api_key if textgen_service else "",
            "api_key": user.api_key
        }
    )



@router.get("/dashboard/add-keys/{user_id}", response_class=HTMLResponse)
def add_keys_page(user_id: int, request: Request, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        return HTMLResponse("User not found", status_code=404)
    return templates.TemplateResponse("add_keys.html", {"request": request, "user_id": user_id, "username": user.username})

# ------------------- API Endpoints -------------------
@router.post("/signup")
def signup(username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    existing_user = db.query(models.User).filter(models.User.username == username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists")

    user = models.User(
        username=username,
        hashed_password=hash_password(password),
        api_key=str(uuid.uuid4()),  # 🔑 Generate API key automatically
        has_purchased=False,
        bearer_token=None,
        created_at=datetime.utcnow()
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"message": "Signup successful", "api_key": user.api_key}


from fastapi.responses import RedirectResponse

from fastapi.responses import RedirectResponse

@router.post("/login")
def login(username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == username).first()
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Redirect to user dashboard
    return RedirectResponse(url=f"/users/dashboard/{user.id}", status_code=303)




@router.post("/purchase")
def purchase(user_id: int = Form(...), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.has_purchased:
        return {"message": "Already purchased", "bearer_token": user.bearer_token}
    user.has_purchased = True
    user.bearer_token = secrets.token_urlsafe(32)
    db.commit()
    db.refresh(user)
    return {"message": "Purchase successful", "bearer_token": user.bearer_token}


@router.post("/user/save-keys")
async def save_keys(user_id: int = Form(...), tts_key: str = Form(...), stt_key: str = Form(...), textgen_key: str = Form(...), db: Session = Depends(get_db)):
    print(f"[DEBUG] save_keys: user_id={user_id}, tts_key={tts_key}, stt_key={stt_key}, textgen_key={textgen_key}")
    # TTS
    tts = db.query(models.UserService).filter_by(user_id=user_id, service_id=1).first()
    if tts:
        tts.api_key = tts_key
    else:
        db.add(models.UserService(user_id=user_id, service_id=1, api_key=tts_key))

    # STT
    stt = db.query(models.UserService).filter_by(user_id=user_id, service_id=2).first()
    if stt:
        stt.api_key = stt_key
    else:
        db.add(models.UserService(user_id=user_id, service_id=2, api_key=stt_key))

    # TextGen
    textgen = db.query(models.UserService).filter_by(user_id=user_id, service_id=3).first()
    if textgen:
        textgen.api_key = textgen_key
    else:
        db.add(models.UserService(user_id=user_id, service_id=3, api_key=textgen_key))

    db.commit()
    return RedirectResponse(f"/users/dashboard/{user_id}", status_code=303)



@router.get("/api/dashboard/{user_id}")
def dashboard(user_id: int, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Fetch API keys from UserService table
    tts_service = db.query(models.UserService).filter_by(user_id=user_id, service_id=1).first()
    stt_service = db.query(models.UserService).filter_by(user_id=user_id, service_id=2).first()
    textgen_service = db.query(models.UserService).filter_by(user_id=user_id, service_id=3).first()

    return {
        "username": user.username,
        "has_purchased": user.has_purchased,
        "bearer_token": user.bearer_token,
        "tts_api_key": tts_service.api_key if tts_service else None,
        "stt_api_key": stt_service.api_key if stt_service else None,
        "textgen_api_key": textgen_service.api_key if textgen_service else None
    }


@router.get("/debug/api-keys")
def debug_api_keys(db: Session = Depends(get_db)):
    users = db.query(models.User).all()
    return {"users": [{"id": u.id, "username": u.username, "api_key": u.api_key} for u in users]}


@router.get("/debug/user-services/{user_id}")
def debug_user_services(user_id: int, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        return {"error": "User not found"}
    user_services = db.query(models.UserService).filter_by(user_id=user_id).all()
    service_info = []
    for us in user_services:
        service = db.query(models.Service).filter(models.Service.id == us.service_id).first()
        service_info.append({
            "service_id": us.service_id,
            "service_name": service.name if service else None,
            "api_key": us.api_key
        })
    return {"user_id": user_id, "username": user.username, "services": service_info}

# users.py - Update dashboard and add provider configuration
@router.get("/dashboard/{user_id}", response_class=HTMLResponse)
def user_dashboard(user_id: int, request: Request, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        return HTMLResponse("User not found", status_code=404)
    
    # Get all available providers
    providers = db.query(models.AIProvider).filter(models.AIProvider.is_active == True).all()
    
    # Get user's provider configurations
    provider_configs = {}
    for provider in providers:
        config = crud.get_user_provider_config(db, user_id, provider.name)
        provider_configs[provider.name] = config.api_key if config else ""
    
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "username": user.username,
            "has_purchased": user.has_purchased,
            "bearer_token": user.bearer_token,
            "user_id": user.id,
            "api_key": user.api_key,
            "providers": providers,
            "provider_configs": provider_configs
        }
    )

@router.post("/user/save-provider-keys")
async def save_provider_keys(
    user_id: int = Form(...),
    google_key: str = Form(None),
    openai_key: str = Form(None),
    anthropic_key: str = Form(None),
    xai_key: str = Form(None),
    db: Session = Depends(get_db)
):
    if google_key:
        crud.update_user_provider_config(db, user_id, "google", google_key)
    if openai_key:
        crud.update_user_provider_config(db, user_id, "openai", openai_key)
    if anthropic_key:
        crud.update_user_provider_config(db, user_id, "anthropic", anthropic_key)
    if xai_key:
        crud.update_user_provider_config(db, user_id, "xai", xai_key)
    
    db.commit()
    return RedirectResponse(f"/users/dashboard/{user_id}", status_code=303)

#get keys from user for each service providers ( google , openai , anthropic , xai)
@router.get("/dashboard/add-keys/{user_id}", response_class=HTMLResponse)
def add_keys_page(user_id: int, request: Request, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        return HTMLResponse("User not found", status_code=404)
    
    # Get all available providers
    providers = db.query(models.AIProvider).filter(models.AIProvider.is_active == True).all()
    
    # Get user's existing API keys for each provider
    user_api_keys = get_user_api_keys(user_id, db)
    
    return templates.TemplateResponse(
        "add_keys.html",
        {
            "request": request,
            "user_id": user_id,
            "username": user.username,
            "providers": providers,
            "user_api_keys": user_api_keys
        }
    )
# ------------------- API Endpoints -------------------