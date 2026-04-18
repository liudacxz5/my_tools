# 脚本路径: backend/app/db/session.py
from typing import Generator
from sqlmodel import create_engine, Session

from backend.app.core.config import settings

# 1. Create DB Engine
# check_same_thread=False is only for SQLite, remove for PostgreSQL
connect_args = {"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}

engine = create_engine(
    settings.DATABASE_URL,
    echo=True,  # Print SQL in Dev mode, disable in Prod
    connect_args=connect_args
)

# 2. Dependency Injection
# Usage in FastAPI route: def read_users(db: Session = Depends(get_db)):
def get_db() -> Generator[Session, None, None]:
    with Session(engine) as session:
        try:
            yield session
        finally:
            session.close()

# 3. Initialize DB (Create Tables)
# Usually called in main.py startup event
def init_db():
    from sqlmodel import SQLModel
    # This will scan all models inheriting from SQLModel and create tables
    SQLModel.metadata.create_all(engine)