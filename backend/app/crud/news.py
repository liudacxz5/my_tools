from typing import Optional, Any
from datetime import datetime
from sqlmodel import Session, select
from backend.app.models.news import DailyNewsArchive

class CRUDNews:
    def get_archive(self, session: Session, type: str, date: str) -> Optional[DailyNewsArchive]:
        """
        根据类型和日期获取归档数据
        """
        statement = select(DailyNewsArchive).where(
            DailyNewsArchive.type == type,
            DailyNewsArchive.date == date
        )
        result = session.exec(statement).first()
        return result

    def save_archive(self, session: Session, type: str, date: str, content: Any) -> DailyNewsArchive:
        """
        保存归档数据。如果已存在则更新，不存在则创建。
        """
        # 1. 尝试查找现有记录
        db_obj = self.get_archive(session, type, date)
        
        if db_obj:
            # 更新
            db_obj.content = content
            db_obj.updated_at = datetime.now()
            session.add(db_obj)
        else:
            # 创建
            db_obj = DailyNewsArchive(
                type=type,
                date=date,
                content=content
            )
            session.add(db_obj)
            
        session.commit()
        session.refresh(db_obj)
        return db_obj

news_crud = CRUDNews()
