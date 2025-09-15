from sqlalchemy.orm import Session
from . import models

def get_user_by_api_key(db: Session, api_key: str):
    return db.query(models.User).filter(models.User.api_key == api_key).first()

def check_user_service_permission(db: Session, user_id: int, service_name: str):
    service = db.query(models.Service).filter(models.Service.name.ilike(service_name)).first()
    print(f"[DEBUG] check_user_service_permission: user_id={user_id}, service_name={service_name}, service_id={service.id if service else None}")
    if not service:
        print("[DEBUG] check_user_service_permission: service not found")
        return False
    has_permission = (
        db.query(models.UserService)
        .filter_by(user_id=user_id, service_id=service.id)
        .first()
        is not None
    )
    print(f"[DEBUG] check_user_service_permission: has_permission={has_permission}")
    return has_permission


def get_service_ai_key(db: Session, service_name: str):
    service = db.query(models.Service).filter(models.Service.name == service_name).first()
    if not service:
        return None
    return db.query(models.AdminAIKey).filter(models.AdminAIKey.service_id == service.id).first()

def get_user_service_by_name(db: Session, user_id: int, service_name: str):
    service = db.query(models.Service).filter(models.Service.name.ilike(service_name)).first()
    print(f"[DEBUG] get_user_service_by_name: user_id={user_id}, service_name={service_name}, service_id={service.id if service else None}")
    if not service:
        return None
    user_service = (
        db.query(models.UserService)
        .filter_by(user_id=user_id, service_id=service.id)
        .first()
    )
    print(f"[DEBUG] get_user_service_by_name: fetched api_key={user_service.api_key if user_service else None}")
    return user_service


# New CRUD functions for provider configurations --- IGNORE ---
def get_user_provider_config(db: Session, user_id: int, provider_name: str):
    provider = db.query(models.AIProvider).filter(
        models.AIProvider.name == provider_name
    ).first()
    if not provider:
        return None
    
    return db.query(models.UserProviderConfig).filter(
        models.UserProviderConfig.user_id == user_id,
        models.UserProviderConfig.provider_id == provider.id
    ).first()

def get_available_providers_for_service(db: Session, service_name: str):
    service = db.query(models.Service).filter(
        models.Service.name.ilike(service_name)
    ).first()
    if not service:
        return []
    
    return db.query(models.ProviderService).filter(
        models.ProviderService.service_id == service.id
    ).all()

def update_user_provider_config(db: Session, user_id: int, provider_name: str, api_key: str):
    provider = db.query(models.AIProvider).filter(
        models.AIProvider.name == provider_name
    ).first()
    if not provider:
        return False
    
    config = db.query(models.UserProviderConfig).filter(
        models.UserProviderConfig.user_id == user_id,
        models.UserProviderConfig.provider_id == provider.id
    ).first()
    
    if config:
        config.api_key = api_key
    else:
        config = models.UserProviderConfig(
            user_id=user_id,
            provider_id=provider.id,
            api_key=api_key
        )
        db.add(config)
    
    db.commit()
    return True