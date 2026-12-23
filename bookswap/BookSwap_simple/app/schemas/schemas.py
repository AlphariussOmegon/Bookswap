from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import Optional

class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=60)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    email: EmailStr
    role: str

class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: Optional[str] = None

class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: Optional[str] = None

class BookCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    author: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=4000)
    condition: str = Field(default="Хорошее", max_length=30)
    estimated_value: float = Field(default=0, ge=0, le=10000000)
    image_url: Optional[str] = None
    category_id: int = Field(gt=0)

class BookRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    author: str
    description: str
    condition: str
    estimated_value: float
    image_url: Optional[str]
    is_available: bool
    category_id: int
    owner_id: int

class ExchangeStatus(BaseModel):
    status: str = Field(pattern="^(accepted|rejected)$")

class ReviewCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=2000)
