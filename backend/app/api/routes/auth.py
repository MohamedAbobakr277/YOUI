from fastapi import APIRouter, HTTPException, Depends, Response, Request
from pydantic import BaseModel
from app.services.auth_service import AuthService
from app.models.user import UserCreate, UserResponse

router = APIRouter(prefix="/auth", tags=["authentication"])
auth_service = AuthService()


class RegisterRequest(BaseModel):
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class AuthResponse(BaseModel):
    user: UserResponse
    message: str


@router.post("/register", response_model=AuthResponse)
async def register(request: RegisterRequest, response: Response):
    try:
        user = await auth_service.register(UserCreate(email=request.email, password=request.password))
        return AuthResponse(user=user, message="Registration successful")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/login", response_model=AuthResponse)
async def login(request: LoginRequest, response: Response):
    try:
        user, access_token, csrf_token = await auth_service.login(request.email, request.password)
        
        response.set_cookie(
            key="access_token",
            value=access_token,
            httponly=True,
            secure=False,  # Set to True in production with HTTPS
            samesite="lax",
            max_age=1800  # 30 minutes
        )
        
        response.set_cookie(
            key="youi_csrf_token",
            value=csrf_token,
            httponly=False,
            secure=False,
            samesite="lax",
            max_age=1800
        )
        
        return AuthResponse(user=user, message="Login successful")
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie("access_token")
    response.delete_cookie("youi_csrf_token")
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
async def get_me(request: Request):
    try:
        access_token = request.cookies.get("access_token")
        if not access_token:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = auth_service.decode_access_token(access_token)
        if not payload or "sub" not in payload:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        user = await auth_service.get_current_user(payload["sub"])
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return user
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))
