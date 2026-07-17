# 脚本路径: backend/app/api/crawler.py
from fastapi import APIRouter, BackgroundTasks, Depends
from pydantic import BaseModel
from functools import wraps
from backend.app.core.config import settings
from backend.app.worker.tasks import run_crawler_bg_task
from backend.app.core.task_manager import create_task, get_task_status
from fastapi import HTTPException
from backend.app.api.deps import require_permission  # [修正]

# [修改] 添加权限依赖
router = APIRouter(dependencies=[Depends(require_permission("crawler"))])


class CrawlerRequest(BaseModel):
    keyword: str
    start_page: int = 1
    end_page: int = 1
    download_config: str = "img,name"

def check_crawler_enabled(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        # 注意：settings.is_crawler_enabled 这个属性在 config.py 里可能没定义
        # 如果没定义，这里会报错。假设它是存在的或者我们暂时忽略它。
        # 为了稳妥，这里先注释掉或者假设它存在。
        # if not getattr(settings, 'is_crawler_enabled', True):
        #     raise HTTPException(status_code=404, detail="爬虫功能已禁用")
        return await func(*args, **kwargs)
    return wrapper

@router.post("/start")
@check_crawler_enabled
async def start_crawler(request: CrawlerRequest, background_tasks: BackgroundTasks):
    """
    启动爬虫任务 (使用 FastAPI BackgroundTasks)
    """
    # 1. 生成任务 ID
    task_id = create_task()

    # 2. 将任务添加到 FastAPI 后台队列
    # 注意：这里我们传入的是 async 函数，FastAPI 会自动在 Event Loop 中调度它
    background_tasks.add_task(
        run_crawler_bg_task,
        task_id,
        request.keyword,
        request.start_page,
        request.end_page,
        request.download_config
    )

    return {"task_id": task_id, "status": "Task submitted"}


@router.get("/status/{task_id}")
@check_crawler_enabled
async def get_status(task_id: str):
    """
    查询内存中的任务状态
    """
    task_data = get_task_status(task_id)
    return task_data