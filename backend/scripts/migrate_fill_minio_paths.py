"""
数据库迁移脚本：为已有数据填充 MinIO 路径
使用方法: python backend/scripts/migrate_fill_minio_paths.py
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
SCRIPT_DIR = Path(__file__).parent
BACKEND_DIR = SCRIPT_DIR.parent
PROJECT_ROOT = BACKEND_DIR.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# 强制设置数据库路径为绝对路径
db_path = BACKEND_DIR / "app" / "toolbox.db"
DATABASE_URL = f"sqlite:///{db_path.absolute()}"

print(f"📌 数据库路径: {db_path.absolute()}")

from sqlmodel import Session, select, create_engine
from backend.app.models.bandai import BandaiModel

# 直接创建 engine（不依赖 settings）
engine = create_engine(DATABASE_URL, echo=False)


def migrate():
    """为已有数据填充 MinIO 路径"""
    print("🚀 开始填充 MinIO 路径...")
    
    try:
        with Session(engine) as session:
            # 查询所有模型
            statement = select(BandaiModel)
            models = session.exec(statement).all()
            
            print(f"📊 找到 {len(models)} 条模型记录")
            
            updated_count = 0
            
            for model in models:
                model_id = str(model.id)
                needs_update = False
                
                # 填充图片路径（按优先级尝试）
                if not model.minio_image_path:
                    # 默认使用 .jpg（上传时通常就是这个）
                    model.minio_image_path = f"images/{model_id}.jpg"
                    needs_update = True
                
                # 填充说明书路径
                if not model.minio_manual_path:
                    model.minio_manual_path = f"manuals/{model_id}.pdf"
                    needs_update = True
                
                if needs_update:
                    session.add(model)
                    updated_count += 1
            
            if updated_count > 0:
                session.commit()
                print(f"✅ 成功更新 {updated_count} 条记录")
            else:
                print("✅ 所有记录已有 MinIO 路径")
            
            # 显示几条示例
            print("\n📋 示例数据（前 5 条）：")
            for i, model in enumerate(models[:5]):
                print(f"  ID: {model.id}")
                print(f"    图片路径: {model.minio_image_path}")
                print(f"    说明书路径: {model.minio_manual_path}")
            
    except Exception as e:
        print(f"❌ 迁移失败: {e}")
        import traceback
        traceback.print_exc()
        raise


if __name__ == "__main__":
    migrate()
    print("\n✨ 迁移完成！")
