from typing import Generator, Optional, Callable
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from pydantic import ValidationError
from sqlmodel import Session

from backend.app.core import security
from backend.app.core.config import settings
from backend.app.core.database import get_session
from backend.app.models.user import User, TokenData
from backend.app.crud.user import user_crud
from backend.app.core.permissions import check_permission as check_role_permission

reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/login/access-token"
)

def get_current_user(
    session: Session = Depends(get_session),
    token: str = Depends(reusable_oauth2)
) -> User:
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
        )
        token_data = TokenData(**payload)
    except (JWTError, ValidationError):
        # 凭据无效/过期应返回 401，而不是 403
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = user_crud.get_by_username(session, username=token_data.sub)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return user

def get_current_active_superuser(
    current_user: User = Depends(get_current_user),
) -> User:
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=400, detail="The user doesn't have enough privileges"
        )
    return current_user

# [新增] 权限检查依赖生成器
def require_permission(resource: str) -> Callable:
    """
    生成一个 FastAPI 依赖项，用于检查当前用户是否有权访问指定资源。
    用法: @router.get("/", dependencies=[Depends(require_permission("gallery"))])
    """
    def _checker(current_user: User = Depends(get_current_user)) -> User:
        # 使用 core/permissions.py 中的逻辑进行检查
        if not check_role_permission(current_user.role, resource):
            raise HTTPException(
                status_code=403, 
                detail=f"Permission denied. Role '{current_user.role}' cannot access '{resource}'."
            )
        return current_user
    return _checker