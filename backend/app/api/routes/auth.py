"""
认证路由 —— 登录/注册/刷新Token
"""
from datetime import timedelta

from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, EmailStr, field_validator

from app.core.security import verify_password, get_password_hash, create_access_token
from app.core.config import settings
from app.core.dependencies import get_current_user
from app.models.user import User, StudentProfile, TeacherProfile

router = APIRouter(prefix="/auth", tags=["认证"])


# ============ 请求/响应模型 ============

class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str
    real_name: str
    role: str = "student"

    @field_validator("role")
    @classmethod
    def validate_role(cls, v):
        if v not in ("student", "teacher"):
            raise ValueError("注册角色只能是 student 或 teacher")
        return v


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class UserInfo(BaseModel):
    id: int
    username: str
    email: str
    real_name: str
    role: str
    avatar: str


# ============ 路由处理 ============

@router.post("/login", response_model=TokenResponse, summary="用户登录")
async def login(data: LoginRequest):
    user = await User.get_or_none(username=data.username, is_active=True)
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )
    
    token = create_access_token(
        data={"sub": str(user.id), "role": user.role},
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
    )
    
    return TokenResponse(
        access_token=token,
        user={
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "real_name": user.real_name,
            "role": user.role,
            "avatar": user.avatar,
        },
    )


@router.post("/register", summary="用户注册")
async def register(data: RegisterRequest):
    # 检查用户名/邮箱唯一性
    if await User.exists(username=data.username):
        raise HTTPException(status_code=400, detail="用户名已存在")
    if await User.exists(email=data.email):
        raise HTTPException(status_code=400, detail="邮箱已被注册")
    
    user = await User.create(
        username=data.username,
        email=data.email,
        hashed_password=get_password_hash(data.password),
        real_name=data.real_name,
        role=data.role,
    )
    
    # 创建对应画像
    if data.role == "student":
        await StudentProfile.create(user=user)
    elif data.role == "teacher":
        await TeacherProfile.create(user=user)
    
    token = create_access_token(data={"sub": str(user.id), "role": user.role})
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "real_name": user.real_name,
            "role": user.role,
        },
    }


@router.get("/me", response_model=UserInfo, summary="获取当前用户信息")
async def get_me(current_user: User = Depends(get_current_user)):
    return UserInfo(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        real_name=current_user.real_name,
        role=current_user.role,
        avatar=current_user.avatar,
    )


@router.post("/logout", summary="退出登录")
async def logout(current_user: User = Depends(get_current_user)):
    # JWT无状态，前端清除Token即可
    # 可以在Redis中加黑名单实现服务端注销
    return {"message": "已退出登录"}
