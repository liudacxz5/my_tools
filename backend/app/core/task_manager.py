# 脚本路径: backend/app/core/task_manager.py
import uuid
import time
from typing import Dict, Any, Optional

# 使用内存字典存储任务状态
# 结构: { "task_id": { "status": "PENDING", "created_at": timestamp, "info": {...}, "result": {...} } }
_tasks: Dict[str, Any] = {}


def create_task() -> str:
    """创建一个新任务并返回 ID"""
    task_id = str(uuid.uuid4())
    _tasks[task_id] = {
        "status": "PENDING",
        "created_at": time.time(),
        "info": {
            "progress": 0,
            "logs": [],
            "stats": {"success": 0, "fail": 0, "total_found": 0}
        },
        "result": None
    }
    # 简单的清理策略：每次创建新任务时，顺便检查有没有非常老的任务（比如超过24小时的），清理掉
    _cleanup_old_tasks()
    return task_id


def update_task_status(task_id: str, status: str, info: Optional[Dict] = None, result: Optional[Dict] = None):
    """更新任务状态"""
    if task_id in _tasks:
        _tasks[task_id]["status"] = status

        if info is not None:
            # 确保 info 字典存在
            if "info" not in _tasks[task_id]:
                _tasks[task_id]["info"] = {}

            current_info = _tasks[task_id]["info"]

            # 1. 特殊处理日志：追加模式
            if "logs" in info:
                if "logs" not in current_info:
                    current_info["logs"] = []
                # 假设传入的是 list，则 extend；如果是 str，则 append
                new_logs = info["logs"]
                if isinstance(new_logs, list):
                    current_info["logs"].extend(new_logs)
                else:
                    current_info["logs"].append(new_logs)
                # 从 info 中移除 logs，避免下面 update 时覆盖掉
                del info["logs"]

            # 2. 特殊处理统计数据：累加模式
            if "stats" in info:
                if "stats" not in current_info:
                    current_info["stats"] = {"success": 0, "fail": 0, "total_found": 0}
                for k, v in info["stats"].items():
                    if k in current_info["stats"]:
                        current_info["stats"][k] += v
                    else:
                        current_info["stats"][k] = v
                del info["stats"]

            # 3. 其他字段（如 progress）直接覆盖更新
            current_info.update(info)

        if result is not None:
            _tasks[task_id]["result"] = result


def get_task_status(task_id: str) -> Dict:
    """获取任务状态"""
    return _tasks.get(task_id, {"status": "NOT_FOUND"})


def _cleanup_old_tasks(retention_seconds: int = 86400):
    """(内部函数) 清理过期的任务记录，防止内存无限膨胀"""
    try:
        current_time = time.time()
        # 找出所有过期的任务 ID
        expired_ids = [
            tid for tid, task in _tasks.items()
            if current_time - task.get("created_at", 0) > retention_seconds
        ]
        # 删除它们
        for tid in expired_ids:
            del _tasks[tid]
    except Exception:
        pass