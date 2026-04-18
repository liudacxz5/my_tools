import os
import re
import socket
import pandas as pd
import pyarrow as pa
import warnings
import boto3
from botocore.client import Config

# 忽略 PyIceberg 的一些非关键警告
warnings.filterwarnings("ignore", category=UserWarning)

try:
    # [修改] 显式导入 RestCatalog，避免 load_catalog 的隐式配置干扰
    from pyiceberg.catalog.rest import RestCatalog
    from pyiceberg.schema import Schema
    from pyiceberg.types import NestedField, IntegerType, StringType
except ImportError:
    print("❌ 请先安装依赖: pip install pyiceberg[s3fs,pyarrow] pandas pyarrow boto3")
    exit(1)


# ================= 复用文件名清洗逻辑 =================
def sanitize_filename(name: str) -> str:
    if not name: return ""
    name = str(name)
    name = name.replace('+', ' AND ')
    replacements = {'/': '-', ':': ' - ', '"': "'", '<': '(', '>': ')', '\\': '-', '|': '-', '?': '', '*': ''}
    for char, replacement in replacements.items():
        name = name.replace(char, replacement)
    name = re.sub(r'[\x00-\x1f\x7f]', '', name)
    return name.strip().strip('.')


def generate_formatted_name(row):
    name_en = row.get('name_en')
    model_id = row.get('id')
    if name_en and pd.notna(name_en) and str(name_en).strip():
        return sanitize_filename(name_en)
    else:
        return f"model_{model_id}"


# ================= 网络诊断 =================
def check_minio_connection(endpoint, access_key, secret_key, bucket_name="warehouse"):
    print(f"🔍 [诊断] 正在尝试使用 boto3 连接 MinIO: {endpoint} ...")
    try:
        s3 = boto3.client('s3',
                          endpoint_url=endpoint,
                          aws_access_key_id=access_key,
                          aws_secret_access_key=secret_key,
                          config=Config(signature_version='s3v4'),
                          region_name='us-east-1'
                          )
        # 尝试列出 bucket
        s3.list_buckets()
        print("   ✅ MinIO 服务连接正常")

        # 检查 bucket 是否存在
        try:
            s3.head_bucket(Bucket=bucket_name)
            print(f"   ✅ Bucket '{bucket_name}' 存在且可访问")
        except Exception as e:
            print(f"   ⚠️  Bucket '{bucket_name}' 访问异常 (可能不影响迁移如果表在其他Bucket): {e}")

        return True
    except Exception as e:
        print(f"   ❌ MinIO 连接失败! 请检查 Docker 是否启动。错误信息:\n   {e}")
        return False


# ================= 主迁移逻辑 =================
def main():
    print("🚀 [Migration] 开始执行 Iceberg 表结构迁移...")

    # 配置信息
    minio_ip = "106.14.153.107"  # 远程服务器 IP
    minio_port = 9000
    rest_port = 18181

    minio_endpoint = f"http://{minio_ip}:{minio_port}"
    rest_uri = f"http://{minio_ip}:{rest_port}"
    access_key = "admin"
    secret_key = "password"

    # 1. 先进行诊断
    if not check_minio_connection(minio_endpoint, access_key, secret_key):
        return

    try:
        # 2. 初始化 Catalog (显式 RestCatalog)
        print(f"🔌 正在连接 Iceberg REST Catalog: {rest_uri}")

        catalog = RestCatalog("demo", **{
            "uri": rest_uri,
            "s3.endpoint": minio_endpoint,
            "s3.access-key-id": access_key,
            "s3.secret-access-key": secret_key,
            "s3.path-style-access": "true",
            "s3.ssl.enabled": "false",
            "s3.region": "us-east-1",
            "s3.connect-timeout": "10.0",
            # 关键：强制 PyArrow 使用对应的实现
            "py-io-impl": "pyiceberg.io.pyarrow.PyArrowFileIO",
        })

        table_name = "bandai_hobby.models"
        try:
            table = catalog.load_table(table_name)
            print(f"✅ 成功加载表元数据: {table_name}")
            print(f"   Location: {table.location()}")
        except Exception as e:
            print(f"❌ 无法加载表 {table_name}。请确认表是否存在。错误: {e}")
            return

        # 3. 读取现有数据
        print("📦 正在读取数据文件 (PyArrow)...")
        # 这一步会触发 S3 连接读取 Avro/Parquet 文件
        df = table.scan().to_pandas()
        print(f"   -> 读取到 {len(df)} 条记录")

        if df.empty:
            print("⚠️ 表为空，无需迁移。")
            return

        # 4. 计算新列
        print("🔄 计算 formatted_name...")
        df['formatted_name'] = df.apply(generate_formatted_name, axis=1)
        df['formatted_name'] = df['formatted_name'].astype('string')

        # 5. 更新 Schema
        print("🛠 更新 Schema...")
        with table.update_schema() as update:
            existing_fields = [f.name for f in table.schema().fields]
            if 'formatted_name' not in existing_fields:
                update.add_column("formatted_name", StringType(), required=False)
                print("   -> 列添加成功")
            else:
                print("   -> 列已存在，跳过")

        # 6. 回写数据
        print("💾 正在回写数据...")
        # 重新加载以获取最新 schema
        table = catalog.load_table(table_name)

        # [新增] 强制指定 Schema，解决 id 字段 nullable=False 的不匹配问题
        # Iceberg 表中 id 是 required，但 Pandas 转换时默认是 optional
        df['id'] = df['id'].astype('int32')

        arrow_schema = pa.schema([
            pa.field("id", pa.int32(), nullable=False),
            pa.field("name_jp", pa.string()),
            pa.field("name_en", pa.string()),
            pa.field("release_date", pa.string()),
            pa.field("image_url", pa.string()),
            pa.field("manual_url", pa.string()),
            pa.field("formatted_name", pa.string())
        ])

        arrow_table = pa.Table.from_pandas(df, schema=arrow_schema)
        table.overwrite(arrow_table)

        print("✅ 迁移成功完成！")
        print(df[['id', 'formatted_name']].head(3))

    except Exception as e:
        print(f"\n❌ 迁移过程中发生错误:")
        print(f"{e}")
        # 如果是 PyArrow 错误，通常比较晦涩，提示检查 Endpoint
        if "AWS Error" in str(e):
            print("\n💡 提示: AWS Error 通常表示 PyArrow 无法连接到 MinIO。")
            print(f"请确认 MinIO 正在运行，且端口 {minio_port} 可从当前环境访问。")


if __name__ == "__main__":
    main()