from sqlalchemy import Column, Integer, String, Text, ForeignKey, UniqueConstraint, TIMESTAMP , Boolean
from sqlalchemy.orm import relationship
from .database import Base
from datetime import datetime


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)  # store hashed password
    api_key = Column(String, unique=True, index=True, nullable=False)
    has_purchased = Column(Boolean, default=False)  # purchase status
    bearer_token = Column(String, unique=True, nullable=True)  # issued after purchase
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    permissions = relationship("UserService", back_populates="user")

    @property
    def services(self):
        return [perm.service for perm in self.permissions]



class Service(Base):
    __tablename__ = "services"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(Text)

    permissions = relationship("UserService", back_populates="service")
    ai_keys = relationship("AdminAIKey", back_populates="service")

    @property
    def users(self):
        # returns a list of User objects assigned to this service
        return [perm.user for perm in self.permissions]



class UserService(Base):
    __tablename__ = "user_services"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)
    api_key = Column(Text, nullable=False)

    user = relationship("User", back_populates="permissions")
    service = relationship("Service", back_populates="permissions")

    __table_args__ = (UniqueConstraint("user_id", "service_id", name="_user_service_uc"),)





class AdminAIKey(Base):
    __tablename__ = "admin_ai_keys"
    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)
    api_key = Column(Text, nullable=False)
    model = Column(String, nullable=True)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    service = relationship("Service", back_populates="ai_keys")

class Purchase(Base):
    __tablename__ = "purchases"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=True)  # optional if purchase is per service
    amount = Column(Integer, nullable=False)
    purchased_at = Column(TIMESTAMP, default=datetime.utcnow)


class AIProvider(Base):
    __tablename__ = "ai_providers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)  # e.g., "google", "openai", "anthropic"
    display_name = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)

class ProviderService(Base):
    __tablename__ = "provider_services"
    id = Column(Integer, primary_key=True, index=True)
    provider_id = Column(Integer, ForeignKey("ai_providers.id"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)
    model_name = Column(String, nullable=False)
    is_default = Column(Boolean, default=False)
    
    provider = relationship("AIProvider")
    service = relationship("Service")

class UserProviderConfig(Base):
    __tablename__ = "user_provider_configs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    provider_id = Column(Integer, ForeignKey("ai_providers.id"), nullable=False)
    api_key = Column(String, nullable=True)  # User's API key for this provider
    is_active = Column(Boolean, default=True)
    
    user = relationship("User")
    provider = relationship("AIProvider")
    __table_args__ = (UniqueConstraint("user_id", "provider_id", name="_user_provider_uc"),)

