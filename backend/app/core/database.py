from sqlmodel import SQLModel, create_engine, Session, select
from backend.app.core.config import settings

# check_same_thread=False 是 SQLite 特有的，用于多线程环境
connect_args = {"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}

engine = create_engine(
    settings.DATABASE_URL, 
    echo=False,  # 设置为 True 可以看到生成的 SQL 语句，方便调试
    connect_args=connect_args
)

def init_db():
    """
    初始化数据库，创建所有表。
    在 main.py 启动时调用。
    """
    # 导入所有模型以确保它们被注册到 SQLModel.metadata
    from backend.app.models.news import DailyNewsArchive
    from backend.app.models.user import User, UserCreate
    from backend.app.models.link import ExternalLink
    from backend.app.models.bandai import BandaiModel  # [新增] 注册 BandaiModel 模型
    from backend.app.crud.user import user_crud
    
    SQLModel.metadata.create_all(engine)
    
    # [新增] 检查并创建默认超级管理员
    with Session(engine) as session:
        user = user_crud.get_by_username(session, username=settings.FIRST_SUPERUSER)
        if not user:
            user_in = UserCreate(
                username=settings.FIRST_SUPERUSER,
                password=settings.FIRST_SUPERUSER_PASSWORD,
                is_superuser=True,
                role="superuser",
                full_name="Initial Superuser"
            )
            user_crud.create(session, obj_in=user_in)
            print(f"Superuser {settings.FIRST_SUPERUSER} created automatically.")

def get_session():
    """
    Dependency for FastAPI to get a database session.
    """
    with Session(engine) as session:
        yield session
