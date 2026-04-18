from typing import Optional
from sqlmodel import SQLModel, Field


class BandaiModelBase(SQLModel):
    """万代模型基础信息"""
    id: int = Field(primary_key=True, description="模型ID")
    name_jp: str = Field(default="", description="日文名称")
    name_en: str = Field(default="", description="英文名称")
    name_cn: str = Field(default="", description="中文名称(手工维护)")
    release_date: str = Field(default="", description="发布日期")
    image_url: str = Field(default="", description="图片URL(Bandai官网)")
    manual_url: str = Field(default="", description="说明书URL(Bandai官网)")
    formatted_name: str = Field(default="", description="格式化名称(用于显示)")


class BandaiModel(BandaiModelBase, table=True):
    __tablename__ = "bandai_model"


class BandaiModelCreate(BandaiModelBase):
    pass


class BandaiModelUpdate(SQLModel):
    name_jp: Optional[str] = None
    name_en: Optional[str] = None
    name_cn: Optional[str] = None
    release_date: Optional[str] = None
    image_url: Optional[str] = None
    manual_url: Optional[str] = None
    formatted_name: Optional[str] = None
