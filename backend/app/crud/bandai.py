from typing import List, Optional
from sqlmodel import Session, select
from backend.app.models.bandai import BandaiModel, BandaiModelCreate, BandaiModelUpdate


class BandaiModelCRUD:
    
    def create(self, session: Session, obj_in: BandaiModelCreate) -> BandaiModel:
        """创建单个模型记录"""
        db_obj = BandaiModel.model_validate(obj_in)
        session.add(db_obj)
        session.commit()
        session.refresh(db_obj)
        return db_obj
    
    def create_many(self, session: Session, data_list: List[BandaiModelCreate]) -> int:
        """批量创建模型记录（使用 upsert 逻辑）"""
        count = 0
        for obj_in in data_list:
            existing = self.get_by_id(session, obj_in.id)
            if existing:
                # 如果已存在，更新
                self.update(session, db_obj=existing, obj_in=obj_in)
            else:
                # 不存在则创建
                self.create(session, obj_in)
            count += 1
        return count
    
    def get_by_id(self, session: Session, model_id: int) -> Optional[BandaiModel]:
        """根据ID查询模型"""
        statement = select(BandaiModel).where(BandaiModel.id == model_id)
        return session.exec(statement).first()
    
    def get_multi(
        self, 
        session: Session, 
        skip: int = 0, 
        limit: int = 100,
        keyword: Optional[str] = None
    ) -> List[BandaiModel]:
        """分页查询模型列表，支持关键词搜索"""
        statement = select(BandaiModel)
        
        if keyword:
            statement = statement.where(
                (BandaiModel.name_jp.contains(keyword)) |
                (BandaiModel.name_en.contains(keyword)) |
                (BandaiModel.formatted_name.contains(keyword))
            )
        
        statement = statement.offset(skip).limit(limit)
        return session.exec(statement).all()
    
    def update(
        self, 
        session: Session, 
        db_obj: BandaiModel, 
        obj_in: BandaiModelCreate | BandaiModelUpdate
    ) -> BandaiModel:
        """更新模型记录"""
        update_data = obj_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        
        session.add(db_obj)
        session.commit()
        session.refresh(db_obj)
        return db_obj
    
    def delete(self, session: Session, model_id: int) -> bool:
        """删除模型记录"""
        db_obj = self.get_by_id(session, model_id)
        if not db_obj:
            return False
        
        session.delete(db_obj)
        session.commit()
        return True
    
    def count(self, session: Session, keyword: Optional[str] = None) -> int:
        """统计模型数量"""
        statement = select(BandaiModel)
        
        if keyword:
            statement = statement.where(
                (BandaiModel.name_jp.contains(keyword)) |
                (BandaiModel.name_en.contains(keyword)) |
                (BandaiModel.formatted_name.contains(keyword))
            )
        
        return len(session.exec(statement).all())


bandai_model_crud = BandaiModelCRUD()
