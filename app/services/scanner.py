import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Brand, Query, ScanResult
from app.services.engines import ScanOutput, get_engines

logger = logging.getLogger(__name__)


class ScannerService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def scan_single(self, query_id: str) -> list[ScanResult]:
        """对单个查询，在所有已配置平台上扫描。返回每个平台的 ScanResult。"""
        query = await self.session.get(Query, query_id)
        if not query:
            raise ValueError("查询不存在")
        brand = await self.session.get(Brand, query.brand_id)
        if not brand:
            raise ValueError("品牌不存在")

        engines = get_engines()
        if not engines:
            raise RuntimeError("没有配置任何 AI 搜索引擎，请在 .env 中设置至少一个平台 API key")

        # 并行扫描所有平台
        semaphore = asyncio.Semaphore(3)  # 限制并发
        tasks = [self._scan_with_engine(engine, query.text, semaphore) for engine in engines]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        scan_results: list[ScanResult] = []
        for engine, result in zip(engines, results):
            if isinstance(result, Exception):
                logger.error("扫描失败 engine=%s query=%s: %s", engine.name, query.id, result)
                continue
            scan = ScanResult(
                brand_id=brand.id,
                query_id=query.id,
                query_text=query.text,
                search_engine=result.engine,
                ai_model=result.model,
                ai_response=result.response,
            )
            self.session.add(scan)
            scan_results.append(scan)

        await self.session.commit()
        for scan in scan_results:
            await self.session.refresh(scan)
        return scan_results

    async def scan_all(self, brand_id: str | None = None) -> list[ScanResult]:
        """扫描所有启用的查询。"""
        stmt = select(Query).where(Query.enabled.is_(True))
        if brand_id:
            stmt = stmt.where(Query.brand_id == brand_id)
        result = await self.session.execute(stmt.order_by(Query.created_at.asc()))
        queries = list(result.scalars().all())

        all_scans: list[ScanResult] = []
        for query in queries:
            try:
                scans = await self.scan_single(query.id)
                all_scans.extend(scans)
                logger.info("查询 %s 扫描完成，%d 个平台返回", query.id, len(scans))
            except Exception:
                logger.exception("扫描查询失败 query_id=%s", query.id)
        return all_scans

    async def _scan_with_engine(
        self, engine: "BaseEngine", query_text: str, semaphore: asyncio.Semaphore
    ) -> ScanOutput:
        """带信号量控制的扫描。"""
        async with semaphore:
            return await engine.scan(query_text)
