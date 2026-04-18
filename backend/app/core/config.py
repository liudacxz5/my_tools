# 脚本路径: backend/app/core/config.py
from typing import List, Dict
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# 根据环境变量 APP_ENV 加载对应的 .env 文件
ENV = os.getenv("APP_ENV", "local")
# env_file = f".env.{ENV}" if ENV != "local" else ".env.local"
env_file = ".env"


class Settings(BaseSettings):
    # =========================================================
    # 项目基础信息
    # =========================================================
    PROJECT_NAME: str
    PROJECT_DESCRIPTION: str
    PROJECT_VERSION: str
    API_V1_STR: str

    # =========================================================
    # 服务器配置 (用于 main.py 启动)
    # =========================================================
    SERVER_HOST: str
    SERVER_PORT: int
    SERVER_RELOAD: bool

    # =========================================================
    # 安全与跨域
    # =========================================================
    # Pydantic Settings 支持自动解析 JSON 格式的字符串列表
    # 在 .env 中写法: BACKEND_CORS_ORIGINS=["http://localhost:5173","http://localhost:8000"]
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost",
        "http://localhost:5173",
        "http://localhost:8000"
    ]

    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8  # 8 days

    # [新增] 默认超级管理员配置
    FIRST_SUPERUSER: str = "admin"
    FIRST_SUPERUSER_PASSWORD: str = "admin123"

    # =========================================================
    # 权限配置 (Role-Based Access Control)
    # =========================================================
    # 定义哪些角色可以访问哪些模块
    # Key: 模块标识 (自定义字符串)
    # Value: 允许的角色列表
    MODULE_PERMISSIONS: Dict[str, List[str]] = {
        "gallery": ["superuser", "admin"],
        "crawler": ["superuser", "admin"],
        "upload": ["superuser", "admin"],
        # "tools": ["superuser", "admin", "user"], # 默认开放给所有登录用户
        # "news60s": ["superuser", "admin", "user", "guest"], # 默认开放给所有人
    }

    # =========================================================
    # 外部组件连接
    # =========================================================
    # Database (默认 SQLite)
    DATABASE_URL: str

    # Redis (用于 Celery)
    REDIS_URL: str

    # minio
    MINIO_ENDPOINT: str
    MINIO_ACCESS_KEY: str
    MINIO_SECRET_KEY: str
    BUCKET_NAME: str

    # 60s Service
    NEWS_60S_API_URL: str = "http://106.14.153.107:4399"

    # 配置读取行为
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / env_file,
        env_file_encoding="utf-8",
        case_sensitive=True,
        # 允许 .env 中存在多余字段而不报错
        extra="ignore"
    )


settings = Settings()
