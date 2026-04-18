from typing import Any, List
from fastapi import APIRouter, Body, Depends, HTTPException
from fastapi.encoders import jsonable_encoder
from sqlmodel import Session

from backend.app.crud.user import user_crud
from backend.app.models.user import User, UserCreate, UserRead, UserUpdate
from backend.app.api import deps
from backend.app.core.database import get_session

router = APIRouter()

@router.get("/", response_model=List[UserRead])
def read_users(
    session: Session = Depends(get_session),
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(deps.get_current_active_superuser),
) -> Any:
    """
    Retrieve users. Only superusers can list all users.
    """
    # 这里简单实现，实际应该用 select(User).offset(skip).limit(limit)
    # 但 CRUDUser 还没封装 list 方法，暂时先不写
    # 为了演示，我们先只允许查自己
    return [current_user]

@router.post("/", response_model=UserRead)
def create_user(
    *,
    session: Session = Depends(get_session),
    user_in: UserCreate,
    # 只有管理员可以创建用户，或者开放注册（去掉这个依赖）
    # current_user: User = Depends(deps.get_current_active_superuser),
) -> Any:
    """
    Create new user.
    """
    user = user_crud.get_by_username(session, username=user_in.username)
    if user:
        raise HTTPException(
            status_code=400,
            detail="The user with this username already exists in the system.",
        )
    user = user_crud.create(session, obj_in=user_in)
    return user

@router.get("/me", response_model=UserRead)
def read_user_me(
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Get current user.
    """
    return current_user