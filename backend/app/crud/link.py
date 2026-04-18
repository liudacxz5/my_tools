from typing import List, Optional
from sqlmodel import Session, select
from backend.app.models.link import ExternalLink, ExternalLinkCreate, ExternalLinkUpdate

class CRUDLink:
    def get_all(self, session: Session) -> List[ExternalLink]:
        statement = select(ExternalLink).order_by(ExternalLink.category, ExternalLink.order)
        return session.exec(statement).all()

    def create(self, session: Session, obj_in: ExternalLinkCreate) -> ExternalLink:
        db_obj = ExternalLink.model_validate(obj_in)
        session.add(db_obj)
        session.commit()
        session.refresh(db_obj)
        return db_obj

    def update(self, session: Session, db_obj: ExternalLink, obj_in: ExternalLinkUpdate) -> ExternalLink:
        link_data = obj_in.model_dump(exclude_unset=True)
        for key, value in link_data.items():
            setattr(db_obj, key, value)
        session.add(db_obj)
        session.commit()
        session.refresh(db_obj)
        return db_obj

    def remove(self, session: Session, id: int) -> ExternalLink:
        statement = select(ExternalLink).where(ExternalLink.id == id)
        obj = session.exec(statement).one()
        session.delete(obj)
        session.commit()
        return obj

link_crud = CRUDLink()