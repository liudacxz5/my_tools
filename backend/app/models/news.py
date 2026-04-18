from typing import Optional, Any
from datetime import datetime
from sqlmodel import SQLModel, Field, Column, JSON
from pydantic import ConfigDict

class DailyNewsArchive(SQLModel, table=True):
    __tablename__ = "daily_news_archive"
    
    # 允许 arbitrary_types 是为了兼容某些 JSON 字段的处理
    model_config = ConfigDict(arbitrary_types_allowed=True)

    id: Optional[int] = Field(default=None, primary_key=True)
    
    # 资讯类型: 60s, ai-news, gold, exchange, history, epic
    type: str = Field(index=True)
    
    # 日期: YYYY-MM-DD
    date: str = Field(index=True)
    
    # 存储完整的 JSON 数据
    # 在 SQLite 中，SQLAlchemy 会自动将其序列化为 JSON 字符串存储
    content: Any = Field(default={}, sa_column=Column(JSON))
    
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    # 联合唯一索引逻辑通常在数据库迁移层面处理，
    # 但在 SQLModel 中我们可以通过业务逻辑来保证 (type + date) 的唯一性
