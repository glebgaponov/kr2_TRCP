from fastapi import FastAPI, HTTPException, Request, Response, Depends, Cookie, Header
from fastapi.responses import JSONResponse
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import uuid
import secrets
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
import models

app = FastAPI(title="FastAPI Контрольная работа №2")

# ==================== Данные для заданий ====================

# Товары для задания 3.2
sample_products = [
    {"product_id": 123, "name": "Smartphone", "category": "Electronics", "price": 599.99},
    {"product_id": 456, "name": "Phone Case", "category": "Accessories", "price": 19.99},
    {"product_id": 789, "name": "Iphone", "category": "Electronics", "price": 1299.99},
    {"product_id": 101, "name": "Headphones", "category": "Accessories", "price": 99.99},
    {"product_id": 202, "name": "Smartwatch", "category": "Electronics", "price": 299.99},
]

sessions: Dict[str, Dict[str, Any]] = {}

SECRET_KEY = "my-super-secret-key-for-session-signing-2025"
serializer = URLSafeTimedSerializer(SECRET_KEY)


# ==================== Задание 3.1 ====================
@app.post("/create_user", response_model=models.UserCreate)
async def create_user(user: models.UserCreate):
    """
    Создание нового пользователя.
    POST /create_user с JSON: {"name": "Alice", "email": "alice@example.com", "age": 30, "is_subscribed": true}
    """
    return user


# ==================== Задание 3.2 ====================
@app.get("/product/{product_id}")
async def get_product(product_id: int):
    """
    Получение информации о товаре по ID.
    GET /product/123
    """
    for product in sample_products:
        if product["product_id"] == product_id:
            return product
    raise HTTPException(status_code=404, detail="Product not found")


@app.get("/products/search")
async def search_products(
    keyword: str,
    category: Optional[str] = None,
    limit: int = 10
):
    """
    Поиск товаров по ключевому слову и категории.
    GET /products/search?keyword=phone&category=Electronics&limit=5
    """
    results = []
    for product in sample_products:
       
        if keyword.lower() in product["name"].lower():
            
            if category is None or product["category"].lower() == category.lower():
                results.append(product)
    

    return results[:limit]


# ==================== Задание 5.1 (Простая cookie-аутентификация) ====================
@app.post("/login-simple")
async def login_simple(request: Request, response: Response):
    """
    Простой вход: устанавливает session_token cookie.
    POST /login-simple с JSON: {"username": "user123", "password": "password123"}
    """
    body = await request.json()
    username = body.get("username")
    password = body.get("password")
    
    # Простая проверка (в реальном приложении должна быть нормальная аутентификация)
    if username == "user123" and password == "password123":
        session_token = str(uuid.uuid4())
        sessions[session_token] = {
            "username": username,
            "user_id": str(uuid.uuid4()),
            "created_at": datetime.now()
        }
        response.set_cookie(
            key="session_token",
            value=session_token,
            httponly=True,
            max_age=3600  # 1 час
        )
        return {"message": "Login successful", "session_token": session_token}
    
    raise HTTPException(status_code=401, detail="Invalid credentials")


@app.get("/user-simple")
async def get_user_simple(session_token: Optional[str] = Cookie(None)):
    """
    Защищённый маршрут с проверкой cookie.
    GET /user-simple (требует session_token cookie)
    """
    if not session_token or session_token not in sessions:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    user_data = sessions[session_token]
    return {
        "message": "Authorized",
        "user": user_data
    }


# ==================== Задание 5.2 (Подписанные cookie) ====================
@app.post("/login")
async def login(request: Request, response: Response):
    """
    Вход с установкой подписанного cookie.
    POST /login с JSON: {"username": "user123", "password": "password123"}
    """
    body = await request.json()
    username = body.get("username")
    password = body.get("password")
    
    # Простая проверка учетных данных
    if username == "user123" and password == "password123":
        # Генерируем уникальный user_id (UUID)
        user_id = str(uuid.uuid4())
        
        # Создаём подписанный токен
        signed_token = serializer.dumps(user_id)
        
        response.set_cookie(
            key="session_token",
            value=signed_token,
            httponly=True,
            max_age=300,  # 5 минут для тестирования
            secure=False   # Для тестирования (в продакшене должно быть True)
        )
        return {"message": "Login successful", "user_id": user_id}
    
    raise HTTPException(status_code=401, detail="Invalid credentials")


def verify_signed_cookie(session_token: Optional[str] = None) -> str:
    """Проверка подписанного cookie и возврат user_id"""
    if not session_token:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        user_id = serializer.loads(session_token, max_age=300)  # 5 минут
        return user_id
    except SignatureExpired:
        raise HTTPException(status_code=401, detail="Session expired")
    except BadSignature:
        raise HTTPException(status_code=401, detail="Invalid session")


@app.get("/profile")
async def get_profile(response: Response, session_token: Optional[str] = Cookie(None)):
    """
    Защищённый маршрут с проверкой подписанного cookie.
    GET /profile (требует session_token cookie)
    """
    user_id = verify_signed_cookie(session_token)
    
    return {
        "message": "Authorized",
        "user_id": user_id,
        "profile": {
            "name": "User",
            "email": "user@example.com"
        }
    }


# ==================== Задание 5.3 (Динамическое время жизни сессии) ====================

session_activity: Dict[str, datetime] = {}


def create_session_token_with_timestamp(user_id: str, timestamp: int) -> str:
    """Создание подписанного токена с timestamp"""
    data = f"{user_id}.{timestamp}"
    return serializer.dumps(data)


def parse_session_token(token: str) -> tuple[str, int]:
    """Разбор токена и возврат (user_id, timestamp)"""
    data = serializer.loads(token)
    parts = data.split('.')
    if len(parts) != 2:
        raise BadSignature("Invalid token format")
    return parts[0], int(parts[1])


def verify_and_update_session(
    session_token: Optional[str] = None,
    current_time: Optional[datetime] = None
) -> tuple[str, Optional[str]]:
    """
    Проверка сессии с динамическим временем жизни.
    Возвращает (user_id, new_token) где new_token может быть None если обновление не требуется.
    """
    if not session_token:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    if current_time is None:
        current_time = datetime.now()
    
    try:
        
        data = serializer.loads(session_token)
        parts = data.split('.')
        if len(parts) != 2:
            raise BadSignature("Invalid token format")
        
        user_id, last_activity_timestamp = parts[0], int(parts[1])
        last_activity = datetime.fromtimestamp(last_activity_timestamp)
        
        time_diff = (current_time - last_activity).total_seconds()
        
        if time_diff > 300:
            raise HTTPException(status_code=401, detail="Session expired")
        
        new_token = None
        if time_diff >= 180:
            new_timestamp = int(current_time.timestamp())
            new_token = serializer.dumps(f"{user_id}.{new_timestamp}")
        
        return user_id, new_token
        
    except SignatureExpired:
        raise HTTPException(status_code=401, detail="Session expired")
    except (BadSignature, ValueError):
        raise HTTPException(status_code=401, detail="Invalid session")


@app.post("/login-advanced")
async def login_advanced(request: Request, response: Response):
    """
    Расширенный вход с поддержкой динамического времени жизни сессии.
    POST /login-advanced с JSON: {"username": "user123", "password": "password123"}
    """
    body = await request.json()
    username = body.get("username")
    password = body.get("password")
    
    if username == "user123" and password == "password123":
        user_id = str(uuid.uuid4())
        current_timestamp = int(datetime.now().timestamp())
        
        token_data = f"{user_id}.{current_timestamp}"
        signed_token = serializer.dumps(token_data)
        
        response.set_cookie(
            key="session_token",
            value=signed_token,
            httponly=True,
            max_age=300,  # 5 минут
            secure=False
        )
        
        session_activity[user_id] = datetime.now()
        
        return {"message": "Login successful", "user_id": user_id}
    
    raise HTTPException(status_code=401, detail="Invalid credentials")


@app.get("/profile-advanced")
async def get_profile_advanced(
    response: Response,
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    """
    Защищённый маршрут с динамическим продлением сессии.
    GET /profile-advanced (требует session_token cookie)
    """
    current_time = datetime.now()
    user_id, new_token = verify_and_update_session(session_token, current_time)
    
    if new_token:
        response.set_cookie(
            key="session_token",
            value=new_token,
            httponly=True,
            max_age=300,
            secure=False
        )
    
    return {
        "message": "Authorized",
        "user_id": user_id,
        "server_time": current_time.isoformat(),
        "profile": {
            "name": "User",
            "email": "user@example.com"
        }
    }


# ==================== Задание 5.4 (Работа с заголовками) ====================

@app.get("/headers")
async def get_headers(
    user_agent: str = Header(..., alias="User-Agent"),
    accept_language: str = Header(..., alias="Accept-Language")
):
    """
    Возвращает заголовки User-Agent и Accept-Language.
    GET /headers
    """
    return {
        "User-Agent": user_agent,
        "Accept-Language": accept_language
    }


@app.get("/info")
async def get_info(
    response: Response,
    user_agent: str = Header(..., alias="User-Agent"),
    accept_language: str = Header(..., alias="Accept-Language")
):
    """
    Возвращает заголовки и дополнительное сообщение.
    GET /info
    """
    # Добавляем заголовок с серверным временем
    response.headers["X-Server-Time"] = datetime.now().isoformat()
    
    return {
        "message": "Добро пожаловать! Ваши заголовки успешно обработаны.",
        "headers": {
            "User-Agent": user_agent,
            "Accept-Language": accept_language
        }
    }


# Альтернативная версия с использованием Pydantic модели
@app.get("/headers-model")
async def get_headers_model(headers: models.CommonHeaders = Depends()):
    """
    Версия /headers с использованием Pydantic модели (с валидацией).
    """
    return {
        "User-Agent": headers.user_agent,
        "Accept-Language": headers.accept_language
    }


@app.get("/info-model")
async def get_info_model(
    response: Response,
    headers: models.CommonHeaders = Depends()
):
    """
    Версия /info с использованием Pydantic модели (с валидацией).
    """
    response.headers["X-Server-Time"] = datetime.now().isoformat()
    
    return {
        "message": "Добро пожаловать! Ваши заголовки успешно обработаны.",
        "headers": {
            "User-Agent": headers.user_agent,
            "Accept-Language": headers.accept_language
        }
    }


# ==================== Дополнительный эндпоинт для выхода ====================
@app.post("/logout")
async def logout(response: Response):
    """Выход из системы - удаление cookie"""
    response.delete_cookie("session_token")
    return {"message": "Logout successful"}


# ==================== Запуск приложения ====================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)