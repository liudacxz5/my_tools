"""
数据库迁移脚本：为 bandai_model 表添加 name_cn 字段
使用方法: python backend/scripts/migrate_add_name_cn.py
"""
import sys
import os

# 添加项目根目录到路径
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

from sqlmodel import text
from backend.app.core.database import engine


def migrate():
    """添加 name_cn 字段到 bandai_model 表"""
    print("🚀 开始数据库迁移...")
    
    try:
        with engine.connect() as conn:
            # 检查表是否存在
            result = conn.execute(text(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='bandai_model'"
            ))
            table_exists = result.fetchone() is not None
            
            if not table_exists:
                print("⚠️  bandai_model 表不存在，正在创建表...")
                # 导入模型并创建表
                from backend.app.models.bandai import BandaiModel
                from sqlmodel import SQLModel
                SQLModel.metadata.create_all(engine)
                print("✅ 表创建成功")
            
            # 检查字段是否已存在
            result = conn.execute(text("PRAGMA table_info(bandai_model)"))
            columns = [row[1] for row in result.fetchall()]
            
            if 'name_cn' in columns:
                print("✅ name_cn 字段已存在，无需迁移")
                return
            
            print("📝 正在添加 name_cn 字段...")
            
            # 添加 name_cn 字段
            conn.execute(text(
                "ALTER TABLE bandai_model ADD COLUMN name_cn VARCHAR DEFAULT ''"
            ))
            conn.commit()
            
            print("✅ 成功添加 name_cn 字段")
            print("   - 字段名: name_cn")
            print("   - 类型: VARCHAR")
            print("   - 默认值: '' (空字符串)")
            
    except Exception as e:
        print(f"❌ 迁移失败: {e}")
        raise


if __name__ == "__main__":
    migrate()
    print("\n✨ 迁移完成！")
