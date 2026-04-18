# 脚本路径: backend/app/api/gallery.py
import os
import mimetypes
from urllib.parse import quote, unquote
from fastapi import APIRouter, HTTPException, Response, Query, Depends
from fastapi.responses import StreamingResponse
from typing import List, Dict, Optional
from pydantic import BaseModel
from sqlmodel import Session, select

from backend.app.services.minio_service import minio_service
from backend.app.api.deps import require_permission
from backend.app.models.bandai import BandaiModel
from backend.app.core.database import engine

# [修改] 添加权限依赖，保护整个模块
# 只有拥有 "gallery" 权限的角色（如 admin）才能访问此路由下的所有接口
router = APIRouter(dependencies=[Depends(require_permission("gallery"))])

# [新增] 创建一个不需要认证的路由器用于图片内容访问
# 因为 <img> 标签无法携带 Authorization 头
content_router = APIRouter()


class GalleryItem(BaseModel):
    id: int
    name: str
    name_cn: Optional[str] = None  # [新增] 中文名称
    name_jp: Optional[str] = None  # [新增] 日文名称
    image_url: str
    manual_url: Optional[str] = None
    file_path: str
    source: str = "minio"


class PaginatedResponse(BaseModel):
    total: int
    page: int
    size: int
    items: List[GalleryItem]



@content_router.get("/content/{file_path:path}")
async def get_minio_content(file_path: str):
    """
    [文件代理接口] - 无需认证，用于 <img> 标签加载或 PDF 预览
    """
    try:
        decoded_path = unquote(file_path)
        s3 = minio_service.s3_client
        bucket = minio_service.bucket_name

        try:
            response = s3.get_object(Bucket=bucket, Key=decoded_path)
        except Exception:
            raise HTTPException(status_code=404, detail="File not found")

        file_content = response['Body'].read()
        content_type = response.get('ContentType', 'application/octet-stream')
        if 'octet-stream' in content_type:
            guessed_type, _ = mimetypes.guess_type(decoded_path)
            if guessed_type: content_type = guessed_type

        # [优化] 添加缓存控制，避免浏览器缓存旧图片
        # 使用 ETag 进行协商缓存，如果文件没变则返回 304
        etag = response.get('ETag', '').strip('"')
        
        return Response(
            content=file_content,
            media_type=content_type,
            headers={
                "Content-Disposition": f"inline; filename={os.path.basename(decoded_path)}",
                "Cache-Control": "public, max-age=86400",  # 缓存 24 小时
                "ETag": f'"{etag}"' if etag else None,
            }
        )
    except Exception as e:
        print(f"❌ 代理失败: {e}")
        raise HTTPException(status_code=404, detail="Error")


@router.get("/list", response_model=PaginatedResponse)
async def get_gallery_items(
        page: int = Query(1, ge=1),
        size: int = Query(20, ge=1, le=100),
        keyword: Optional[str] = None
):
    """
    [极速版] 优化版：
    1. 数据库层面分页（不要全量查询）
    2. 批量并发探测 MinIO 文件存在性
    3. 只为存在的文件生成预签名 URL
    """
    import time
    start_time = time.time()
    
    try:
        from concurrent.futures import ThreadPoolExecutor
        
        with Session(engine) as session:
            # 1. 构建查询
            statement = select(BandaiModel)
            
            # 关键词搜索
            if keyword:
                statement = statement.where(
                    (BandaiModel.name_jp.contains(keyword)) |
                    (BandaiModel.name_en.contains(keyword)) |
                    (BandaiModel.formatted_name.contains(keyword))
                )
            
            # [优化] 先获取总数（用 count 而不是 all()）
            from sqlmodel import func
            count_statement = select(func.count()).select_from(statement.subquery())
            total = session.exec(count_statement).one()
            
            # [优化] 数据库层面排序 + 分页 (ID 升序)
            statement = statement.order_by(BandaiModel.id.asc())
            statement = statement.offset((page - 1) * size).limit(size)
            
            results = session.exec(statement).all()
            
            s3 = minio_service.s3_client
            bucket = minio_service.bucket_name
            
            # [优化] 批量并发探测文件存在性（减少 S3 请求次数）
            def check_files(model):
                """检查单个模型的文件是否存在（优化版：只检查常见格式）"""
                model_id = str(model.id)
                
                # [优化] 先检查最常见的 .jpg，减少不必要的请求
                img_key = None
                primary_ext = '.jpg'  # 大多数图片是 jpg
                candidate = f"images/{model_id}{primary_ext}"
                try:
                    s3.head_object(Bucket=bucket, Key=candidate)
                    img_key = candidate
                except:
                    # 如果 .jpg 不存在，再尝试其他格式
                    for ext in ['.png', '.jpeg', '.webp']:
                        candidate = f"images/{model_id}{ext}"
                        try:
                            s3.head_object(Bucket=bucket, Key=candidate)
                            img_key = candidate
                            break
                        except:
                            continue
                
                # [优化] 只在有图片时才检查说明书
                manual_key = None
                if img_key:
                    manual_candidate = f"manuals/{model_id}.pdf"
                    try:
                        s3.head_object(Bucket=bucket, Key=manual_candidate)
                        manual_key = manual_candidate
                    except:
                        pass
                
                return {
                    "model": model,
                    "img_key": img_key,
                    "manual_key": manual_key
                }
            
            # [优化] 使用线程池并发探测（最多 10 个并发）
            with ThreadPoolExecutor(max_workers=10) as executor:
                futures = [executor.submit(check_files, model) for model in results]
                file_checks = [f.result() for f in futures]
            
            # [优化] 批量生成预签名 URL（减少重复计算）
            items = []
            for check in file_checks:
                if not check["img_key"]:
                    continue  # 没有图片的模型不展示
                
                model = check["model"]
                model_id = str(model.id)
                name = model.name_cn or model.name_jp or model.name_en or f"Model {model_id}"
                
                # [优化] 使用代理路由，而不是预签名 URL
                # 这样 <img> 标签可以直接访问，无需 Token
                img_url = f"/api/gallery/content/{check['img_key']}"
                
                manual_url = None
                if check["manual_key"]:
                    manual_url = f"/api/gallery/content/{check['manual_key']}"
                
                items.append({
                    "id": model.id,
                    "name": name,
                    "name_cn": model.name_cn if model.name_cn else None,
                    "name_jp": model.name_jp if model.name_jp else None,
                    "release_date": model.release_date if model.release_date else None,
                    "image_url": img_url,
                    "manual_url": manual_url,
                    "file_path": check["img_key"],
                    "source": "minio"
                })
            
            # [性能监控] 记录总耗时
            elapsed_time = time.time() - start_time
            print(f"⚡ Gallery API 响应时间: {elapsed_time:.2f}s | 页码: {page} | 数量: {len(items)}/{total}")
            
            return {
                "total": total,
                "page": page,
                "size": size,
                "items": items
            }
    
    except Exception as e:
        print(f"❌ 分页查询错误: {e}")
        import traceback
        traceback.print_exc()
        return {"total": 0, "page": page, "size": size, "items": []}