from typing import Optional
from sqlmodel import SQLModel, Field

class ExternalLinkBase(SQLModel):
    name: str = Field(index=True)
    url: str
    icon: Optional[str] = None
    category: str = Field(default="Default", index=True)
    description: Optional[str] = None
    is_public: bool = True
    order: int = Field(default=0)

class ExternalLink(ExternalLinkBase, table=True):
    __tablename__ = "external_link"
    id: Optional[int] = Field(default=None, primary_key=True)

class ExternalLinkCreate(ExternalLinkBase):
    pass

class ExternalLinkUpdate(SQLModel):
    name: Optional[str] = None
    url: Optional[str] = None
    icon: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    is_public: Optional[bool] = None
    order: Optional[int] = None