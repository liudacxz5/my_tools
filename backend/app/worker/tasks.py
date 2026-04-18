# 脚本路径: backend/app/worker/tasks.py
import asyncio
import traceback
from sqlmodel import Session
from backend.app.services.bandai_service import BandaiScraperService
from backend.app.core.task_manager import update_task_status
from backend.app.core.database import engine


async def run_crawler_bg_task(task_id: str, keyword: str, start_page: int, end_page: int, download_config: str):
    """
    使用 asyncio 运行的后台爬虫任务 (带进度统计)
    """
    update_task_status(task_id, "STARTED", info={'log': '任务启动...', 'progress': 0})

    service = BandaiScraperService()

    results = {
        "total_found": 0,
        "pages_processed": 0,
        "logs": []
    }

    current_page = start_page
    # 如果 end_page 为 0，默认爬取 3 页
    target_end = end_page if end_page > 0 else (start_page + 2)
    total_pages_to_crawl = target_end - start_page + 1

    try:
        while current_page <= target_end:
            # 计算进度 (百分比)
            # 例如: start=1, end=5. total=5.
            # 正在处理 1: (0/5)*100 = 0%
            # 处理完 1: (1/5)*100 = 20%
            current_progress = int(((current_page - start_page) / total_pages_to_crawl) * 100)

            log_msg = f"正在爬取第 {current_page} 页..."
            results["logs"].append(log_msg)

            # 更新状态：日志 + 进度
            update_task_status(task_id, "PROGRESS", info={
                'logs': [log_msg],
                'progress': current_progress
            })

            # 1. 获取信息 (线程池运行)
            models = await asyncio.to_thread(service.get_model_info, keyword, current_page)

            if not models:
                update_task_status(task_id, "PROGRESS", info={'logs': ["当前页无数据，停止翻页。"]})
                results["logs"].append("当前页无数据，停止翻页。")
                break

            # 2. 下载资源 (线程池运行)
            page_success = 0
            page_fail = 0

            if models:
                # [优化] 在下载前立即更新进度
                update_task_status(task_id, "PROGRESS", info={
                    'logs': [f"📥 开始下载 {len(models)} 个模型的素材..."],
                })
                
                download_logs = await asyncio.to_thread(service.download_assets, models, download_config)
                results["logs"].extend(download_logs)

                # 简单解析日志来统计成功/失败
                for log in download_logs:
                    if "下载成功" in log or "跳过已存在" in log:
                        page_success += 1
                    elif "下载失败" in log or "下载异常" in log:
                        page_fail += 1

                # [优化] 下载完成后立即更新
                update_task_status(task_id, "PROGRESS", info={
                    'logs': [f"✅ 下载完成: {page_success} 成功, {page_fail} 失败"],
                    'progress': current_progress + 5  # 稍微增加一点进度
                })

                # 3. 上传到 MinIO
                update_task_status(task_id, "PROGRESS", info={
                    'logs': [f"☁️ 开始上传到 MinIO..."],
                })
                
                upload_logs = await asyncio.to_thread(service.upload_to_minio, models, download_config)
                results["logs"].extend(upload_logs)
                
                # 判断是否成功上传
                uploaded_to_minio = any("✅ 上传" in log for log in upload_logs)
                
                # [优化] 上传完成后立即更新
                update_task_status(task_id, "PROGRESS", info={
                    'logs': [f"✅ MinIO 上传完成"],
                    'progress': current_progress + 10
                })

                # 4. 写入 SQLite 数据库
                update_task_status(task_id, "PROGRESS", info={
                    'logs': [f"💾 保存数据到数据库..."],
                })
                
                def save_to_db():
                    with Session(engine) as session:
                        return service.save_to_database(session, models, uploaded_to_minio)
                
                db_log = await asyncio.to_thread(save_to_db)
                results["logs"].append(db_log)

                results["total_found"] += len(models)
                
                # [优化] 数据库保存完成后更新
                update_task_status(task_id, "PROGRESS", info={
                    'logs': [f"✅ 第 {current_page} 页处理完成"],
                    'progress': int(((current_page - start_page + 1) / total_pages_to_crawl) * 100)  # 计算真实进度
                })

            # 实时更新统计数据
            update_task_status(task_id, "PROGRESS", info={
                'logs': download_logs + upload_logs + ([db_log] if models else []),
                'stats': {
                    'success': page_success,
                    'fail': page_fail,
                    'total_found': len(models)
                }
            })

            results["pages_processed"] += 1
            current_page += 1

            await asyncio.sleep(1)

        # 任务完成，进度设为 100
        update_task_status(task_id, "SUCCESS", info={'progress': 100}, result=results)

    except Exception as e:
        error_msg = f"任务发生未捕获异常: {str(e)}"
        print(traceback.format_exc())
        results["logs"].append(error_msg)
        update_task_status(task_id, "FAILURE", info={'logs': [error_msg]}, result=results)