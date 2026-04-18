from typing import Optional
from sqlmodel import Session, select
from backend.app.models.user import User, UserCreate, UserUpdate
from backend.app.core.security import get_password_hash, verify_password

class CRUDUser:
    def get_by_username(self, session: Session, username: str) -> Optional[User]:
        statement = select(User).where(User.username == username)
        return session.exec(statement).first()

    def create(self, session: Session, obj_in: UserCreate) -> User:
        db_obj = User(
            username=obj_in.username,
            hashed_password=get_password_hash(obj_in.password),
            email=obj_in.email,
            full_name=obj_in.full_name,
            is_superuser=obj_in.is_superuser,
            role=obj_in.role,  # [新增] 保存角色
        )
        session.add(db_obj)
        session.commit()
        session.refresh(db_obj)
        return db_obj

    def authenticate(self, session: Session, username: str, password: str) -> Optional[User]:
        user = self.get_by_username(session, username)
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user

user_crud = CRUDUser()