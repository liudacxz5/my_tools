from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from backend.app.core.database import get_session
from backend.app.models.link import ExternalLink, ExternalLinkCreate, ExternalLinkUpdate
from backend.app.crud.link import link_crud
from backend.app.api.deps import require_permission, get_current_user
from backend.app.models.user import User

router = APIRouter()

@router.get("/", response_model=List[ExternalLink])
def read_links(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user) # 只要登录用户都能看
) -> Any:
    """
    获取所有链接
    """
    links = link_crud.get_all(session)
    # 如果是普通用户，只返回 is_public=True 的链接
    if current_user.role not in ["superuser", "admin"]:
        links = [link for link in links if link.is_public]
    return links

@router.post("/", response_model=ExternalLink, dependencies=[Depends(require_permission("tools"))])
def create_link(
    *,
    session: Session = Depends(get_session),
    link_in: ExternalLinkCreate,
) -> Any:
    """
    创建新链接 (需要 tools 权限，即 admin/superuser)
    """
    link = link_crud.create(session, obj_in=link_in)
    return link

@router.put("/{id}", response_model=ExternalLink, dependencies=[Depends(require_permission("tools"))])
def update_link(
    *,
    session: Session = Depends(get_session),
    id: int,
    link_in: ExternalLinkUpdate,
) -> Any:
    """
    更新链接
    """
    link = session.get(ExternalLink, id)
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    link = link_crud.update(session, db_obj=link, obj_in=link_in)
    return link

@router.delete("/{id}", response_model=ExternalLink, dependencies=[Depends(require_permission("tools"))])
def delete_link(
    *,
    session: Session = Depends(get_session),
    id: int,
) -> Any:
    """
    删除链接
    """
    link = session.get(ExternalLink, id)
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    link = link_crud.remove(session, id=id)
    return link