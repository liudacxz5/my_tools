# 脚本路径: backend/app/core/celery_app.py
from celery import Celery
from app.core.config import settings

# Initialize Celery Instance
# 'worker' is the name of the Celery instance
celery_app = Celery("worker", broker=settings.REDIS_URL, backend=settings.REDIS_URL)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    # Auto-discover tasks: looks for tasks in app/worker/ directory
    # Ensure your task file has @celery_app.task decorator
    imports=["app.worker.tasks"]
)