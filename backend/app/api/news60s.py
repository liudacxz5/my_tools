from fastapi import APIRouter, HTTPException, Response, Query, Depends
from fastapi.responses import StreamingResponse
from sqlmodel import Session
from datetime import datetime
import httpx
from backend.app.core.config import settings
from backend.app.core.database import get_session
from backend.app.crud.news import news_crud

router = APIRouter()

async def get_cached_news(
    session: Session,
    type_key: str,
    api_path: str,
    force_refresh: bool = False
):
    """
    通用函数：获取缓存的新闻数据，如果不存在或过期则请求 API 并缓存。
    """
    today = datetime.now().strftime("%Y-%m-%d")
    
    # 1. 尝试从数据库获取
    if not force_refresh:
        cached_data = news_crud.get_archive(session, type_key, today)
        if cached_data:
            return cached_data.content

    # 2. 请求上游 API
    target_url = f"{settings.NEWS_60S_API_URL}{api_path}"
    print(f"请求上游 API: {target_url}")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(target_url)
            response.raise_for_status()
            data = response.json()
            
            # 提取实际的数据部分 (通常在 data 字段中)
            # 注意：这里我们保存整个 response.json() 还是只保存 data 字段？
            # 为了保持与直接请求 API 的一致性，我们保存整个 JSON 响应，
            # 或者只保存 data 部分。根据之前的代码，前端似乎期望 data 字段。
            # 这里我们保存整个 JSON，但在返回时可能需要根据前端逻辑调整。
            # 观察之前的代码，前端直接使用 response.json()，然后取 .data
            # 所以我们这里保存整个 JSON 结构。
            
            # 3. 保存到数据库
            # 注意：对于某些接口（如汇率），可能一天内会更新多次。
            # 目前的逻辑是按天缓存。如果需要更细粒度，可以修改 get_archive 的逻辑。
            # 对于汇率和金价，我们暂时也按天缓存，或者允许 force_refresh。
            
            # 只有当 data['code'] == 200 时才缓存
            if data.get("code") == 200:
                news_crud.save_archive(session, type_key, today, data)
            
            return data
            
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=f"Upstream service error: {str(e)}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/60s", summary="【日更】每天 60 秒读懂世界", tags=["周期资讯"])
async def get_60s(session: Session = Depends(get_session)):
    return await get_cached_news(session, "60s", "/v2/60s")


@router.get("/ai-news", summary="【日更】AI 资讯快报", tags=["周期资讯"])
async def get_ai_news(session: Session = Depends(get_session)):
    return await get_cached_news(session, "ai-news", "/v2/ai-news")


@router.get("/bing", summary="【日更】必应每日壁纸", tags=["周期资讯"])
async def get_bing_image():
    # 图片流不适合存 JSON 库，保持原样
    target_url = f"{settings.NEWS_60S_API_URL}/v2/bing"
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(target_url)
            response.raise_for_status()
            return Response(content=response.content, media_type="image/png")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to fetch image: {str(e)}")


@router.get("/exchange-rate", summary="【日更】当日货币汇率", tags=["周期资讯"])
async def get_exchange_rate(session: Session = Depends(get_session)):
    # 汇率可能需要更频繁更新，这里暂时按天缓存
    return await get_cached_news(session, "exchange-rate", "/v2/exchange-rate")


@router.get("/today-in-history", summary="【日更】历史上的今天", tags=["周期资讯"])
async def get_today_in_history(session: Session = Depends(get_session)):
    return await get_cached_news(session, "today-in-history", "/v2/today-in-history")


@router.get("/epic", summary="【周更】Epic Games 游戏", tags=["周期资讯"])
async def get_epic(session: Session = Depends(get_session)):
    # Epic 是周更，按天缓存没问题
    return await get_cached_news(session, "epic", "/v2/epic")


@router.get("/gold-price", summary="黄金价格", tags=["实用功能"])
async def get_gold_price(session: Session = Depends(get_session)):
    return await get_cached_news(session, "gold-price", "/v2/gold-price")


@router.get("/moyu", summary="摸鱼日报", tags=["实用功能"])
async def get_moyu(session: Session = Depends(get_session)):
    return await get_cached_news(session, "moyu", "/v2/moyu")


@router.get("/fanyi/translate", summary="在线翻译", tags=["实用功能"])
async def get_fanyi_translate(
    text: str = Query(..., description="翻译文本"),
    from_lang: str = Query("auto", alias="from", description="源语言类型"),
    to_lang: str = Query("zh", alias="to", description="目标语言类型")
):
    # 翻译是实时功能，不需要缓存
    target_url = f"{settings.NEWS_60S_API_URL}/v2/fanyi"
    params = {
        "text": text,
        "from": from_lang,
        "to": to_lang
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(target_url, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=f"Upstream service error: {str(e)}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/fanyi/langs", summary="在线翻译支持的语言列表", tags=["实用功能"])
async def get_fanyi_langs(session: Session = Depends(get_session)):
    # 语言列表很少变动，可以缓存
    # 但为了简单，这里暂时不缓存，或者也可以缓存
    return await get_cached_news(session, "fanyi-langs", "/v2/fanyi/langs")
