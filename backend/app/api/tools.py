# 脚本路径: backend/app/api/tools.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import json
from typing import Optional, Any

router = APIRouter()


# --- 1. JSON 格式化工具 ---

class JsonFormatRequest(BaseModel):
    raw_data: str
    indent: int = 4
    sort_keys: bool = False


@router.post("/json/format")
async def format_json(request: JsonFormatRequest):
    """
    后端处理 JSON 格式化
    虽然前端也能做，但这里演示“后端脚本处理逻辑”的模式
    """
    try:
        # 尝试解析 JSON
        data = json.loads(request.raw_data)

        # 重新格式化
        formatted_str = json.dumps(
            data,
            indent=request.indent,
            sort_keys=request.sort_keys,
            ensure_ascii=False  # 保证中文不乱码
        )
        return {"status": "success", "result": formatted_str}
    except json.JSONDecodeError as e:
        return {"status": "error", "message": f"无效的 JSON 格式: {e}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# --- 2. SQL 格式化工具 ---

class SqlFormatRequest(BaseModel):
    sql: str
    keyword_case: str = 'upper'  # upper, lower, capitalize
    indent_style: str = 'standard'  # standard, tabular
    reindent: bool = True


@router.post("/sql/format")
async def format_sql(request: SqlFormatRequest):
    """
    后端处理 SQL 格式化
    使用 sqlparse 库进行专业的 SQL 格式化
    """
    try:
        import sqlparse
        
        # 配置格式化参数
        formatted_sql = sqlparse.format(
            request.sql,
            keyword_case=request.keyword_case,
            identifier_case=None,  # 保持标识符原样
            reindent=request.reindent,
            indent_width=4,
            indent_tabs=False if request.indent_style == 'standard' else True,
            strip_comments=False,
            use_space_around_operators=True
        )
        
        return {"status": "success", "result": formatted_sql}
    except ImportError:
        return {
            "status": "error",
            "message": "sqlparse 库未安装，请在后端运行: pip install sqlparse"
        }
    except Exception as e:
        return {"status": "error", "message": f"格式化失败: {str(e)}"}

# --- 未来在这里增加更多工具 ---
# @router.post("/text/translate")
# def translate_text(...): ...