from pydantic import BaseModel, Field, field_validator
from typing import Optional
import re


# ==================== Задание 3.1 ====================
class UserCreate(BaseModel):
    """Модель для создания пользователя"""
    name: str = Field(..., min_length=1, max_length=100, description="Имя пользователя")
    email: str = Field(..., description="Email пользователя")
    age: Optional[int] = Field(None, ge=1, description="Возраст пользователя")
    is_subscribed: Optional[bool] = Field(False, description="Подписка на рассылку")
    
    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        """Валидация формата email"""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, value):
            raise ValueError("Неверный формат email")
        return value.lower()


# ==================== Задание 3.2 ====================
class Product(BaseModel):
    """Модель товара"""
    product_id: int
    name: str
    category: str
    price: float


# ==================== Задание 5.4 ====================
class CommonHeaders(BaseModel):
    """Модель для обработки заголовков"""
    user_agent: str = Field(..., alias="User-Agent", description="User-Agent заголовок")
    accept_language: str = Field(..., alias="Accept-Language", description="Accept-Language заголовок")
    
    @field_validator("accept_language")
    @classmethod
    def validate_accept_language(cls, value: str) -> str:
        """Валидация формата Accept-Language"""
        # Паттерн для проверки Accept-Language
        # Пример: en-US,en;q=0.9,es;q=0.8
        pattern = r'^([a-zA-Z]{2}(-[a-zA-Z]{2})?(;q=[01](\.\d{1,3})?)?)(,\s*[a-zA-Z]{2}(-[a-zA-Z]{2})?(;q=[01](\.\d{1,3})?)?)*$'
        if not re.match(pattern, value):
            raise ValueError("Неверный формат Accept-Language")
        return value
    
    class Config:
        populate_by_name = True