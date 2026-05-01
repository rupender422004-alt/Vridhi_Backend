from pydantic import BaseModel
from typing import Optional

class ProductCreate(BaseModel):
    name: Optional[str] = ""
    category: Optional[str] = ""
    price: Optional[str] = ""
    description: Optional[str] = ""
    url: Optional[str] = ""
    competitor_url: Optional[str] = None
    user_id: int
    # (Upar ka ProductCreate wala code waise hi rehne dein)

class UserCreate(BaseModel):
    name: str
    email: str
    password: str

class UserLogin(BaseModel):
    email: str
    password: str