# 脚本路径: backend/app/api/bandai.py
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from sqlmodel import Session
from typing import Optional, List
import os

from backend.app.core.database import get_session
from backend.app.crud.bandai import bandai_model_crud
from backend.app.models.bandai import BandaiModel, BandaiModelUpdate
from backend.app.api.deps import require_permission
from backend.app.services.minio_service import minio_service

router = APIRouter(prefix="/bandai", tags=["bandai"])


@router.get("/", response_model=List[dict])
async def get_all_model_ids(
    session: Session = Depends(get_session)
):
    """
    获取所有模型的 ID 列表（用于导航）
    """
    from sqlmodel import select
    statement = select(BandaiModel.id).order_by(BandaiModel.id)
    results = session.exec(statement).all()
    return [{"id": model_id} for model_id in results]


@router.get("/{model_id}", response_model=BandaiModel)
async def get_model_detail(
    model_id: int,
    session: Session = Depends(get_session)
):
    """
    获取模型详细信息
    """
    model = bandai_model_crud.get_by_id(session, model_id)
    if not model:
        raise HTTPException(status_code=404, detail=f"模型 ID {model_id} 不存在")
    return model


@router.put("/{model_id}", response_model=BandaiModel)
async def update_model_detail(
    model_id: int,
    model_update: BandaiModelUpdate,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("crawler"))
):
    """
    更新模型详细信息（需要 crawler 权限）
    可以编辑所有字段，包括 name_cn（中文名称）
    """
    # 查找模型
    db_model = bandai_model_crud.get_by_id(session, model_id)
    if not db_model:
        raise HTTPException(status_code=404, detail=f"模型 ID {model_id} 不存在")
    
    # 更新模型
    updated_model = bandai_model_crud.update(session, db_obj=db_model, obj_in=model_update)
    return updated_model


@router.delete("/{model_id}")
async def delete_model(
    model_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("crawler"))
):
    """
    删除模型记录（需要 crawler 权限）
    """
    success = bandai_model_crud.delete(session, model_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"模型 ID {model_id} 不存在")
    return {"message": f"模型 {model_id} 已删除"}


@router.post("/{model_id}/upload-image")
async def upload_model_image(
    model_id: int,
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
    current_user=Depends(require_permission("crawler"))
):
    """
    上传/替换模型图片（需要 crawler 权限）
    自动上传到 MinIO，并更新数据库中的 image_url
    """
    # 验证文件类型
    allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp']
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="只支持 JPG、PNG、WEBP 格式的图片")
    
    # 验证文件大小（最大 10MB）
    file.file.seek(0, 2)  # 移动到文件末尾
    file_size = file.file.tell()
    file.file.seek(0)  # 重置指针
    
    if file_size > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="图片大小不能超过 10MB")
    
    # 检查模型是否存在
    db_model = bandai_model_crud.get_by_id(session, model_id)
    if not db_model:
        raise HTTPException(status_code=404, detail=f"模型 ID {model_id} 不存在")
    
    try:
        # 确定文件扩展名
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in ['.jpg', '.jpeg', '.png', '.webp']:
            ext = '.jpg'  # 默认使用 .jpg
        
        # 构建 MinIO 对象路径
        object_name = f"images/{model_id}{ext}"
        
        # 上传到 MinIO
        minio_service.s3_client.upload_fileobj(
            file.file,
            minio_service.bucket_name,
            object_name,
            ExtraArgs={'ContentType': file.content_type}
        )
        
        # [注意] 数据库的 image_url 字段原本用于存储 Bandai 官网 URL
        # 这里我们不修改数据库，只返回代理 URL 给前端使用
        # 如果需要在详情页显示上传的图片，前端直接使用返回的 proxy_url
        
        # 生成代理 URL 返回给前端（不存入数据库）
        proxy_url = f"/api/gallery/content/{object_name}"
        
        return {
            "message": "图片上传成功",
            "url": proxy_url,  # 返回代理 URL 供前端立即显示
            "object_name": object_name,
            "model_id": model_id
        }
        
    except Exception as e:
        print(f"❌ 上传图片失败: {e}")
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")
