from fastapi import APIRouter, Request, Form, Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.database import SessionLocal, get_db
from app.models import User, Service, UserService
from app.users import hash_password
import uuid

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


#get user data for each service providers
def get_user_api_keys(user_id: int, db: Session):
    user_services = db.query(UserService).filter(UserService.user_id == user_id).all()
    return {us.service_id: us.api_key for us in user_services}

# Admin Dashboard
@router.get("/admin", response_class=HTMLResponse)
def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    users = db.query(User).all()
    services = db.query(Service).all()
    return templates.TemplateResponse(
        "admin_dashboard.html", {"request": request, "users": users, "services": services}
    )


# Add User Page
@router.get("/admin/add-user", response_class=HTMLResponse)
def add_user_page(request: Request, db: Session = Depends(get_db)):
    services = db.query(Service).all()
    return templates.TemplateResponse(
        "add_user.html", {"request": request, "services": services}
    )


# Add User POST
@router.post("/admin/add-user")
async def add_user(request: Request, db: Session = Depends(get_db)):
    form_data = await request.form()

    username = form_data["username"]
    password = form_data["password"]
    user_api_key = str(uuid.uuid4())  # Internal user key
    hashed_pw = hash_password(password)
    user = User(username=username, api_key=user_api_key, hashed_password=hashed_pw)
    
    db.add(user)
    db.commit()
    db.refresh(user)

    selected_services = form_data.getlist("service_ids")
    for sid in selected_services:
        service_api_key = form_data.get(f"api_key_{sid}", "").strip()  # User-provided API key
        db.add(UserService(user_id=user.id, service_id=int(sid), api_key=service_api_key))

    db.commit()
    return RedirectResponse("/admin", status_code=303)



# Add Service Page
@router.get("/admin/add-service", response_class=HTMLResponse)
def add_service_page(request: Request):
    return templates.TemplateResponse("add_service.html", {"request": request})


# Add Service POST
@router.post("/admin/add-service")
def add_service(
    name: str = Form(...), description: str = Form(...), db: Session = Depends(get_db)
):
    service = Service(name=name, description=description)
    db.add(service)
    db.commit()
    return RedirectResponse("/admin", status_code=303)


# Remove User
@router.post("/admin/remove-user/{user_id}")
def remove_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        # Remove associated UserService entries
        db.query(UserService).filter(UserService.user_id == user_id).delete()
        db.delete(user)
        db.commit()
    return RedirectResponse("/admin", status_code=303)


# Remove Service
@router.post("/admin/remove-service/{service_id}")
def remove_service(service_id: int, db: Session = Depends(get_db)):
    service = db.query(Service).filter(Service.id == service_id).first()
    if service:
        # Remove all user-service mappings for this service
        db.query(UserService).filter(UserService.service_id == service_id).delete()
        db.delete(service)
        db.commit()
    return RedirectResponse("/admin", status_code=303)

#Add Service provider names page
@router.get("/admin/service-providers", response_class=HTMLResponse)
def service_providers_page(request: Request):
    return templates.TemplateResponse("service_providers.html", {"request": request})


@router.post("/admin/service-providers")
def add_service_provider(
    name: str = Form(...), display_name: str = Form(...), db: Session = Depends(get_db)
):
    from app.models import AIProvider
    provider = AIProvider(name=name, display_name=display_name, is_active=True)
    db.add(provider)
    db.commit()
    return RedirectResponse("/admin/service-providers", status_code=303)

#remove service provider
@router.post("/admin/remove-service-provider/{provider_id}")
def remove_service_provider(provider_id: int, db: Session = Depends(get_db)):
    from app.models import AIProvider
    provider = db.query(AIProvider).filter(AIProvider.id == provider_id).first()
    if provider:
        db.delete(provider)
        db.commit()
    return RedirectResponse("/admin/service-providers", status_code=303)

