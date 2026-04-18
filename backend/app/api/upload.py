# 脚本路径: backend/app/api/upload.py
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from typing import Optional
from sqlmodel import Session, select

from backend.app.services.minio_service import minio_service
from backend.app.api.deps import require_permission
from backend.app.models.bandai import BandaiModel
from backend.app.core.database import engine
import os

# [修改] 添加权限依赖
router = APIRouter(dependencies=[Depends(require_permission("upload"))])

@router.post("/check_match")
async def check_filename_match(filename: str = Form(...)):
    """
    检查上传的文件名，优先尝试匹配 ID，或者 formatted_name
    """
    clean_name = os.path.splitext(filename)[0]
    
    try:
        with Session(engine) as session:
            # 尝试按 formatted_name 匹配
            statement = select(BandaiModel).where(BandaiModel.formatted_name == clean_name)
            result = session.exec(statement).first()
            
            if result:
                return {
                    "matched": True,
                    "model_id": result.id,
                    "model_name": result.name_en,
                    "sanitized_name": clean_name
                }
            
            return {"matched": False, "sanitized_name": clean_name}
    except Exception as e:
        return {"matched": False, "error": str(e)}


@router.post("/manual")
async def upload_manual(
        file: UploadFile = File(...),
        model_id: Optional[int] = Form(None)
):
    """
    上传接口：如果提供了 model_id，强制重命名为 {id}.ext
    """
    try:
        ext = os.path.splitext(file.filename)[1].lower()
        is_image = ext in ['.jpg', '.jpeg', '.png', '.webp']

        # 1. 确定 MinIO 存储路径
        if model_id:
            # [核心重构] 有 ID，强制改名
            final_filename = f"{model_id}{ext}"
            print(f"📥 [Upload] ID匹配成功，重命名: {file.filename} -> {final_filename}")
        else:
            # 无 ID，保留原名 (或报错，取决于严格程度，这里暂时允许)
            final_filename = file.filename
            print(f"⚠️ [Upload] 无 ID 关联，保留原名: {final_filename}")

        object_folder = "images" if is_image else "manuals"
        object_name = f"{object_folder}/{final_filename}"

        # 2. 上传 MinIO
        minio_url = minio_service.upload_file(file, object_name)

        # 3. 更新数据库 (如果关联了 ID)
        updated_db = False
        db_message = "No ID provided"

        if model_id:
            try:
                with Session(engine) as session:
                    # 查找对应的记录
                    statement = select(BandaiModel).where(BandaiModel.id == int(model_id))
                    db_model = session.exec(statement).first()
                    
                    if db_model:
                        # 更新对应的 URL 字段
                        if is_image:
                            db_model.image_url = object_name
                        else:
                            db_model.manual_url = object_name
                        
                        session.add(db_model)
                        session.commit()
                        session.refresh(db_model)
                        
                        updated_db = True
                        db_message = f"Updated ID {model_id}"
            except Exception as e:
                print(f"❌ 更新数据库失败: {e}")
                db_message = f"DB update failed: {str(e)}"

        return {
            "status": "success",
            "url": minio_url,
            "filename": final_filename,
            "db_updated": updated_db,
            "match_key": model_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))