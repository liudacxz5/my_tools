# 脚本路径: backend/app/services/minio_service.py
import boto3
import os
import re
from botocore.client import Config
from fastapi import UploadFile
from backend.app.core.config import settings

class MinioService:
    def __init__(self):
        # 解析 settings.REDIS_URL 或者使用默认配置
        # 这里为了演示，硬编码 MinIO 配置，建议放入 .env
        self.s3_endpoint = settings.MINIO_ENDPOINT
        self.access_key = settings.MINIO_ACCESS_KEY
        self.secret_key = settings.MINIO_SECRET_KEY
        self.bucket_name = settings.BUCKET_NAME

        self.s3_client = boto3.client(
            's3',
            endpoint_url=self.s3_endpoint,
            aws_access_key_id=self.access_key,
            aws_secret_access_key=self.secret_key,
            config=Config(signature_version='s3v4'),
            region_name='us-east-1'
        )
        self._ensure_bucket_exists()

    def _ensure_bucket_exists(self):
        try:
            self.s3_client.head_bucket(Bucket=self.bucket_name)
        except:
            try:
                self.s3_client.create_bucket(Bucket=self.bucket_name)
            except Exception as e:
                print(f"创建 Bucket 失败: {e}")

    def upload_file(self, file: UploadFile, object_name: str) -> str:
        """上传文件并返回可访问的 URL"""
        try:
            self.s3_client.upload_fileobj(
                file.file,
                self.bucket_name,
                object_name,
                ExtraArgs={'ContentType': file.content_type}
            )
            # 返回 MinIO 的访问路径
            return f"{self.s3_endpoint}/{self.bucket_name}/{object_name}"
        except Exception as e:
            print(f"上传失败: {e}")
            raise e

    # 复用爬虫里的文件名清洗逻辑，用于匹配
    @staticmethod
    def sanitize_filename(name: str) -> str:
        if not name: return "unknown_model"
        name = name.replace('+', ' AND ')
        replacements = {'/': '-', ':': ' - ', '"': "'", '<': '(', '>': ')', '\\': '-', '|': '-', '?': '', '*': ''}
        for char, replacement in replacements.items():
            name = name.replace(char, replacement)
        name = re.sub(r'[\x00-\x1f\x7f]', '', name)
        return name.strip().strip('.')
    
    def get_presigned_url(self, object_name: str, expires_in: int = 3600) -> str:
        """
        生成 MinIO 文件的预签名 URL
        :param object_name: 对象名称（如 images/12345.jpg）
        :param expires_in: URL 有效时间（秒），默认 1 小时
        :return: 预签名 URL
        """
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': object_name
                },
                ExpiresIn=expires_in
            )
            return url
        except Exception as e:
            print(f"生成预签名 URL 失败: {e}")
            raise e

# 单例模式
minio_service = MinioService()