from pydantic import BaseModel
from typing import List

class ServiceAssignment(BaseModel):
    service_id: int  # just the service the user is assigned to

class UserCreate(BaseModel):
    username: str
    services: List[ServiceAssignment]

# Existing AI schemas
class AIRequest(BaseModel):
    service: str
    input_data: dict

class AIResponse(BaseModel):
    service: str
    result: dict

class UserResponse(BaseModel):
    id: int
    username: str
    api_key: str

    class Config:
        orm_mode = True
