# 脚本路径: run.py
"""
后端启动入口

用法（在项目根目录执行）:
    python run.py

开发时也可以用热重载方式启动:
    uvicorn backend.app.main:app --reload --app-dir .
"""
import os
import sys

import uvicorn

# 确保项目根目录在 sys.path 中，才能以 backend.app.xxx 形式导入
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.app.core.config import settings


def main():
    uvicorn.run(
        "backend.app.main:app",
        host="0.0.0.0",
        port=settings.SERVER_PORT,
        reload=settings.SERVER_RELOAD,
        reload_dirs=["backend/app"],  # 只监控 app 目录
        app_dir=ROOT_DIR,
    )


if __name__ == "__main__":
    main()
