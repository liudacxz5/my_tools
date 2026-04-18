# 脚本路径: backend/app/services/bandai_service.py
import os
import requests
import re
import time
import unicodedata
import socket
import logging
import warnings
from bs4 import BeautifulSoup
from typing import List, Dict, Any, Optional
from sqlmodel import Session

from backend.app.core.config import settings
from backend.app.crud.bandai import bandai_model_crud
from backend.app.models.bandai import BandaiModelCreate
from backend.app.services.minio_service import minio_service

logger = logging.getLogger(__name__)
warnings.filterwarnings("ignore", category=UserWarning)


class BandaiScraperService:
    def __init__(self, download_dir: str = "downloads"):
        # 实际路径: backend/static/downloads
        base_static = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "static")
        self.download_dir = os.path.join(base_static, download_dir)
        if not os.path.exists(self.download_dir):
            os.makedirs(self.download_dir)

        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }

    # 这个方法保留用于清洗数据库中的 name 字段，但不再用于生成文件名
    def _sanitize_filename(self, name: str) -> str:
        if not name: return "unknown_model"
        name = name.replace('+', ' AND ')
        replacements = {'/': '-', ':': ' - ', '"': "'", '<': '(', '>': ')', '\\': '-', '|': '-', '?': '', '*': ''}
        for char, replacement in replacements.items():
            name = name.replace(char, replacement)
        name = re.sub(r'[\x00-\x1f\x7f]', '', name)
        return name.strip().strip('.')

    def get_model_info(self, keyword: str, page: int = 1) -> List[Dict]:
        base_url = "https://manual.bandai-hobby.net/?sort=old"
        params = {'freeword': keyword, 'page': page}

        logger.info(f"正在爬取第 {page} 页: {keyword}")
        try:
            response = requests.get(base_url, params=params, headers=self.headers, timeout=10)
            response.raise_for_status()
        except Exception as e:
            logger.error(f"请求页面失败: {e}")
            return []

        soup = BeautifulSoup(response.text, 'html.parser')
        models = []
        links = soup.find_all('a', href=lambda href: href and '/menus/detail/' in href)

        for link in links:
            try:
                href = link.get('href')
                parts = href.strip('/').split('/')
                model_id = parts[-1] if parts else None
                if not model_id or not model_id.isdigit(): continue

                name_div = link.find('div', class_='bl_result_name')
                name_jp, name_en = "", ""
                if name_div:
                    en_span = name_div.find('span', class_='bl_result_name_en')
                    if en_span:
                        name_en = unicodedata.normalize('NFKC', en_span.get_text(strip=True))
                        en_span.extract()
                    name_jp = unicodedata.normalize('NFKC', name_div.get_text(strip=True))

                if not name_jp and not name_en:
                    name_jp = unicodedata.normalize('NFKC', link.get_text(strip=True))

                date_dd = link.find('dl', class_='bl_result_caption')
                release_date = ""
                if date_dd:
                    dd = date_dd.find('dd')
                    if dd: release_date = unicodedata.normalize('NFKC', dd.get_text(strip=True))

                img_div = link.find('div', class_='bl_result_img')
                image_url = ""
                if img_div:
                    img = img_div.find('img')
                    if img:
                        src = img.get('src')
                        image_url = f"https://manual.bandai-hobby.net{src}" if src and not src.startswith(
                            'http') else src

                # 添加 formatted_name 字段存入数据库，方便人类阅读，但不用于文件名
                formatted_name = self._sanitize_filename(name_en) if name_en else f"model_{model_id}"

                models.append({
                    'id': int(model_id),
                    'name_jp': name_jp,
                    'name_en': name_en,
                    'release_date': release_date,
                    'image_url': image_url,
                    'manual_url': f"https://manual.bandai-hobby.net/viewer.php?file=/pdf/{model_id}.pdf",
                    'formatted_name': formatted_name
                })
            except Exception as e:
                logger.error(f"解析单个模型出错: {e}")
                continue

        seen_ids = set()
        unique_models = []
        for model in models:
            if model['id'] not in seen_ids:
                unique_models.append(model)
                seen_ids.add(model['id'])

        return unique_models

    def download_assets(self, model_list: List[Dict], config_str: str = "img,name"):
        config_types = [t.strip().lower() for t in config_str.split(',')]
        do_pdf = 'pdf' in config_types
        do_img = 'img' in config_types

        results = []

        for model in model_list:
            model_id = model.get('id')
            # [核心重构] 文件名强制使用 ID
            # 这里的 base_filename 用于本地临时存储，最终同步到 MinIO 时也会是这个名字
            base_filename = str(model_id)

            tasks = []
            if do_pdf:
                tasks.append({
                    "type": "PDF",
                    "url": f"https://manual.bandai-hobby.net/pdf/{model_id}.pdf",
                    "filename": f"{base_filename}.pdf",
                    "is_optional": False
                })
            if do_img and model.get('image_url'):
                img_url = model['image_url']
                # 检查原图后缀
                ext = ".png" if ".png" in img_url.lower() else ".jpg"
                tasks.append({
                    "type": "IMG",
                    "url": img_url,
                    "filename": f"{base_filename}{ext}",
                    "is_optional": True
                })

            for task in tasks:
                filepath = os.path.join(self.download_dir, task['filename'])
                if os.path.exists(filepath):
                    results.append(f"跳过已存在: {task['filename']}")
                    continue

                try:
                    with requests.get(task['url'], headers=self.headers, stream=True, timeout=30) as r:
                        if r.status_code == 200:
                            with open(filepath, 'wb') as f:
                                for chunk in r.iter_content(chunk_size=8192):
                                    f.write(chunk)
                            results.append(f"下载成功: {task['filename']}")
                        else:
                            if not task['is_optional']:
                                results.append(f"下载失败({r.status_code}): {task['filename']}")
                except Exception as e:
                    results.append(f"下载异常: {task['filename']} - {str(e)}")

        return results

    def upload_to_minio(self, model_list: List[Dict], config_str: str = "img,pdf") -> List[str]:
        """
        将本地下载的文件上传到 MinIO
        
        Args:
            model_list: 模型数据列表
            config_str: 上传配置，如 "img,pdf"
            
        Returns:
            上传结果日志列表
        """
        config_types = [t.strip().lower() for t in config_str.split(',')]
        do_pdf = 'pdf' in config_types
        do_img = 'img' in config_types
        
        results = []
        s3 = minio_service.s3_client
        bucket = minio_service.bucket_name
        
        for model in model_list:
            model_id = str(model.get('id'))
            
            # 上传图片
            if do_img:
                for ext in ['.jpg', '.png', '.jpeg', '.webp']:
                    local_file = os.path.join(self.download_dir, f"{model_id}{ext}")
                    if os.path.exists(local_file):
                        object_name = f"images/{model_id}{ext}"
                        try:
                            # [优化] 先检查 MinIO 中是否已存在
                            s3.head_object(Bucket=bucket, Key=object_name)
                            results.append(f"⏭️ 跳过已存在(MinIO): {object_name}")
                            break  # 找到一个就停止
                        except:
                            # 文件不存在，执行上传
                            try:
                                with open(local_file, 'rb') as f:
                                    s3.upload_file(
                                        local_file,
                                        bucket,
                                        object_name,
                                        ExtraArgs={'ContentType': f'image/{ext[1:]}' if ext != '.jpeg' else 'image/jpeg'}
                                    )
                                results.append(f"✅ 上传图片: {object_name}")
                                logger.info(f"成功上传 {object_name} 到 MinIO")
                                break  # 找到一个就停止
                            except Exception as e:
                                results.append(f"❌ 上传图片失败 {model_id}{ext}: {str(e)}")
                                logger.error(f"上传图片失败: {e}")
            
            # 上传 PDF
            if do_pdf:
                pdf_file = os.path.join(self.download_dir, f"{model_id}.pdf")
                if os.path.exists(pdf_file):
                    object_name = f"manuals/{model_id}.pdf"
                    try:
                        # [优化] 先检查 MinIO 中是否已存在
                        s3.head_object(Bucket=bucket, Key=object_name)
                        results.append(f"⏭️ 跳过已存在(MinIO): {object_name}")
                    except:
                        # 文件不存在，执行上传
                        try:
                            with open(pdf_file, 'rb') as f:
                                s3.upload_file(
                                    pdf_file,
                                    bucket,
                                    object_name,
                                    ExtraArgs={'ContentType': 'application/pdf'}
                                )
                            results.append(f"✅ 上传PDF: {object_name}")
                            logger.info(f"成功上传 {object_name} 到 MinIO")
                        except Exception as e:
                            results.append(f"❌ 上传PDF失败 {model_id}.pdf: {str(e)}")
                            logger.error(f"上传PDF失败: {e}")
        
        return results
    
    def save_to_database(self, session: Session, data_list: List[Dict], uploaded_to_minio: bool = False) -> str:
        """
        将爬取的模型数据保存到 SQLite 数据库
        
        Args:
            session: 数据库会话
            data_list: 模型数据列表
            
        Returns:
            操作结果消息
        """
        if not data_list:
            return "没有数据需要保存"

        try:
            # 转换为 Pydantic 模型
            model_objects = []
            for item in data_list:
                model_id = item['id']
                
                # 始终保存 Bandai 官网的原始 URL（用于"访问官网"功能）
                image_url = item.get('image_url', '')  # 官网原始图片 URL
                manual_url = item.get('manual_url', '')  # 官网原始说明书 URL
                
                model_obj = BandaiModelCreate(
                    id=model_id,
                    name_jp=item.get('name_jp', ''),
                    name_en=item.get('name_en', ''),
                    release_date=item.get('release_date', ''),
                    image_url=image_url,
                    manual_url=manual_url,
                    formatted_name=item.get('formatted_name', '')
                )
                model_objects.append(model_obj)
            
            # 批量保存（自动处理 upsert）
            count = bandai_model_crud.create_many(session, model_objects)
            
            return f"成功保存 {count} 条数据到 SQLite 数据库"

        except Exception as e:
            logger.error(f"保存数据到数据库失败: {e}")
            return f"数据库保存失败: {str(e)}"