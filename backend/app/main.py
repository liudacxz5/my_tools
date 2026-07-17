# 脚本路径: backend/app/main.py
import os
import sys
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager

# 确保项目根目录在 sys.path 中
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

from backend.app.core.config import settings
from backend.app.core.database import init_db  # [新增] 引入数据库初始化函数
from backend.app.api.crawler import router as crawler_router
from backend.app.api.upload import router as upload_router
from backend.app.api.tools import router as tools_router
# [新增] 引入图库路由（带权限保护）
from backend.app.api.gallery import router as gallery_router
# [新增] 引入图库内容路由（无需认证，用于图片加载）
from backend.app.api.gallery import content_router as gallery_content_router
# [新增] 引入 60s 新闻路由
from backend.app.api.news60s import router as news60s_router
# [新增] 引入用户认证路由
from backend.app.api.login import router as login_router
from backend.app.api.users import router as users_router
# [新增] 引入链接管理路由
from backend.app.api.links import router as links_router
# [新增] 引入万代模型详情路由
from backend.app.api.bandai import router as bandai_router
# [新增] 引入小游戏路由
from backend.app.api.games import router as games_router

# [新增] 生命周期管理
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时初始化数据库
    init_db()
    yield
    # 关闭时清理资源 (如果有)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.PROJECT_DESCRIPTION,
    version=settings.PROJECT_VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan  # [新增] 注册生命周期
)

if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(login_router, prefix=settings.API_V1_STR, tags=["Login"])
app.include_router(users_router, prefix=f"{settings.API_V1_STR}/users", tags=["Users"])
app.include_router(links_router, prefix=f"{settings.API_V1_STR}/links", tags=["Links"])
app.include_router(bandai_router, prefix=settings.API_V1_STR, tags=["Bandai"])
app.include_router(crawler_router, prefix="/api/crawler", tags=["Crawler"])
app.include_router(upload_router, prefix="/api/upload", tags=["Upload"])
app.include_router(tools_router, prefix="/api/tools", tags=["Tools"])
# [新增] 注册图库路由（带权限保护）
app.include_router(gallery_router, prefix="/api/gallery", tags=["Gallery"])
# [新增] 注册图库内容路由（无需认证，用于 <img> 标签加载）
app.include_router(gallery_content_router, prefix="/api/gallery", tags=["Gallery-Content"])
# [新增] 注册 60s 新闻路由
app.include_router(news60s_router, prefix="/api/news60s", tags=["News60s"])
# [新增] 注册小游戏路由
app.include_router(games_router, prefix="/api/games", tags=["Games"])

@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "message": "Backend is running",
        "version": settings.PROJECT_VERSION
    }

STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR)

app.mount("/assets", StaticFiles(directory=os.path.join(STATIC_DIR, "assets")), name="assets")
downloads_dir = os.path.join(STATIC_DIR, "downloads")
if not os.path.exists(downloads_dir):
    os.makedirs(downloads_dir)
app.mount("/downloads", StaticFiles(directory=downloads_dir), name="downloads")

@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    if full_path.startswith("api"):
        return {"error": "API not found"}
    index_file = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "Frontend not built yet. Run `npm run build`"}

if __name__ == "__main__":
    uvicorn.run(
        "backend.app.main:app",
        host="0.0.0.0",
        port=settings.SERVER_PORT,
        reload=settings.SERVER_RELOAD,
        reload_dirs=["backend/app"],  # 只监控 app 目录
        app_dir=ROOT_DIR
    )