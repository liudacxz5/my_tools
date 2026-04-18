from typing import Optional
from sqlmodel import SQLModel, Field

class UserBase(SQLModel):
    username: str = Field(index=True, unique=True)
    email: Optional[str] = None
    full_name: Optional[str] = None
    is_active: bool = True
    is_superuser: bool = False
    # [新增] 角色字段: "superuser", "admin", "user", "guest"
    role: str = Field(default="user")

class User(UserBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    hashed_password: str

class UserCreate(UserBase):
    password: str

class UserRead(UserBase):
    id: int

class UserUpdate(SQLModel):
    email: Optional[str] = None
    full_name: Optional[str] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None
    is_superuser: Optional[bool] = None
    role: Optional[str] = None

# 用于 Token 返回
class Token(SQLModel):
    access_token: str
    token_type: str

class TokenData(SQLModel):
    # [修正] 将 username 改为 sub，与 JWT payload 保持一致
    sub: Optional[str] = None