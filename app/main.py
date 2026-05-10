import logging
from contextlib import asynccontextmanager
from typing import Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import brands, content, queries, scans
from app.config import settings
from app.database import async_session_maker, close_db, get_session, init_db
from app.models import Brand, ContentGap, GeneratedContent, ScanResult
from app.schemas import BrandCreate
from app.services.analyzer import AnalyzerService
from app.services.brand import BrandService
from app.services.scanner import ScannerService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
templates = Jinja2Templates(directory="app/templates")
scheduler = AsyncIOScheduler(timezone="Asia/Shanghai")


async def scheduled_scan_job() -> None:
    async with async_session_maker() as session:
        try:
            scanner = ScannerService(session)
            analyzer = AnalyzerService(session)
            scans = await scanner.scan_all()
            for scan in scans:
                await analyzer.analyze_response(scan.id)
            logger.info("定时扫描完成，共扫描 %s 条查询", len(scans))
        except Exception:
            logger.exception("定时扫描失败")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    scheduler.add_job(
        scheduled_scan_job,
        "cron",
        hour=settings.scan_schedule_hour,
        minute=settings.scan_schedule_minute,
        id="daily_geo_scan",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("GEO Service 已启动，定时扫描时间 %02d:%02d", settings.scan_schedule_hour, settings.scan_schedule_minute)
    try:
        yield
    finally:
        scheduler.shutdown(wait=False)
        await close_db()


app = FastAPI(title="GEO Service", version="0.1.0", lifespan=lifespan)
app.include_router(brands.router)
app.include_router(queries.router)
app.include_router(scans.router)
app.include_router(content.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "OK"}


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, session: AsyncSession = Depends(get_session)):
    brands_result = await session.execute(select(Brand).order_by(Brand.created_at.desc()))
    scan_result = await session.execute(select(ScanResult).order_by(ScanResult.scanned_at.desc()).limit(10))
    brands_list = list(brands_result.scalars().all())
    recent_scans = list(scan_result.scalars().all())
    mention_rate = sum(1 for scan in recent_scans if scan.brand_mentioned) / len(recent_scans) if recent_scans else 0
    trend = _build_trend(recent_scans)
    return templates.TemplateResponse(
        "dashboard.html",
        {"request": request, "brands": brands_list, "recent_scans": recent_scans, "mention_rate": mention_rate, "trend": trend},
    )


@app.get("/brands", response_class=HTMLResponse)
async def brands_page(request: Request, session: AsyncSession = Depends(get_session)):
    brand_list = await BrandService(session).list()
    return templates.TemplateResponse("brands.html", {"request": request, "brands": brand_list})


@app.post("/brands")
async def create_brand_from_form(
    name: str = Form(...),
    aliases: str = Form(""),
    competitors: str = Form(""),
    industry: str = Form(""),
    website: str = Form(""),
    session: AsyncSession = Depends(get_session),
):
    data = BrandCreate(
        name=name,
        aliases=_split_csv(aliases),
        competitors=_split_csv(competitors),
        industry=industry or None,
        website=website or None,
    )
    await BrandService(session).create(data)
    return RedirectResponse(url="/brands", status_code=303)


@app.delete("/brands/{brand_id}")
async def delete_brand_from_page(brand_id: str, session: AsyncSession = Depends(get_session)):
    deleted = await BrandService(session).delete(brand_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="品牌不存在")
    return RedirectResponse(url="/brands", status_code=303)


@app.get("/report", response_class=HTMLResponse)
async def report_page(request: Request, session: AsyncSession = Depends(get_session)):
    scans_result = await session.execute(select(ScanResult).order_by(ScanResult.scanned_at.desc()).limit(50))
    gaps_result = await session.execute(select(ContentGap).order_by(ContentGap.created_at.desc()).limit(20))
    contents_result = await session.execute(select(GeneratedContent).order_by(GeneratedContent.created_at.desc()).limit(20))
    return templates.TemplateResponse(
        "report.html",
        {
            "request": request,
            "scans": list(scans_result.scalars().all()),
            "gaps": list(gaps_result.scalars().all()),
            "contents": list(contents_result.scalars().all()),
        },
    )


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _build_trend(scans: list[ScanResult]) -> list[dict[str, Any]]:
    recent = list(reversed(scans[-7:])) if len(scans) > 7 else list(reversed(scans))
    return [{"label": str(index + 1), "rate": 1.0 if scan.brand_mentioned else 0.0} for index, scan in enumerate(recent)]
