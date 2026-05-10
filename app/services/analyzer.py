import logging
import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Brand, ScanResult
from app.services.llm import LLMService

logger = logging.getLogger(__name__)


class AnalyzerService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.llm = LLMService()

    async def analyze_response(self, scan_result_id: str) -> ScanResult:
        scan_result = await self.session.get(ScanResult, scan_result_id)
        if not scan_result:
            raise ValueError("扫描结果不存在")
        brand = await self.session.get(Brand, scan_result.brand_id)
        if not brand:
            raise ValueError("品牌不存在")
        names = [brand.name, *brand.aliases]
        regex_mentioned = any(re.search(re.escape(name), scan_result.ai_response, re.I) for name in names if name)
        fallback = {
            "brand_mentioned": regex_mentioned,
            "mention_count": sum(len(re.findall(re.escape(name), scan_result.ai_response, re.I)) for name in names if name),
            "sentiment": "unknown" if not regex_mentioned else "neutral",
            "competitors_mentioned": [],
            "competitor_details": {},
            "analysis_summary": "正则初筛完成，LLM 分析不可用。",
        }
        try:
            analysis = await self._llm_analyze(brand, scan_result, regex_mentioned)
        except Exception:
            logger.exception("LLM 精细分析失败，使用正则结果")
            analysis = fallback
        self._apply_analysis(scan_result, analysis)
        await self.session.commit()
        await self.session.refresh(scan_result)
        return scan_result

    async def analyze_batch(self, brand_id: str | None = None) -> list[ScanResult]:
        stmt = select(ScanResult)
        if brand_id:
            stmt = stmt.where(ScanResult.brand_id == brand_id)
        result = await self.session.execute(stmt.order_by(ScanResult.scanned_at.desc()))
        analyzed: list[ScanResult] = []
        for scan_result in result.scalars().all():
            try:
                analyzed.append(await self.analyze_response(scan_result.id))
            except Exception:
                logger.exception("分析扫描结果失败 scan_result_id=%s", scan_result.id)
        return analyzed

    async def _llm_analyze(self, brand: Brand, scan_result: ScanResult, regex_mentioned: bool) -> dict[str, Any]:
        messages = [
            {"role": "system", "content": "你是 GEO 结果分析器，只返回合法 JSON。"},
            {
                "role": "user",
                "content": (
                    f"品牌：{brand.name}\n别名：{brand.aliases}\n竞品：{brand.competitors}\n"
                    f"正则初筛是否提及品牌：{regex_mentioned}\n"
                    f"问题：{scan_result.query_text}\n回答：\n{scan_result.ai_response}\n\n"
                    "请返回 JSON：{\"brand_mentioned\": true, \"mention_count\": 1, "
                    "\"sentiment\": \"positive|neutral|negative|unknown\", "
                    "\"competitors_mentioned\": [\"竞品名\"], "
                    "\"competitor_details\": {\"竞品名\": {\"count\": 1, \"sentiment\": \"neutral\", \"context\": \"上下文\"}}, "
                    "\"analysis_summary\": \"一句话总结\"}。"
                ),
            },
        ]
        return await self.llm.json_chat(messages)

    def _apply_analysis(self, scan_result: ScanResult, analysis: dict[str, Any]) -> None:
        scan_result.brand_mentioned = bool(analysis.get("brand_mentioned", False))
        scan_result.mention_count = int(analysis.get("mention_count", 0) or 0)
        scan_result.sentiment = analysis.get("sentiment", "unknown")
        scan_result.competitors_mentioned = list(analysis.get("competitors_mentioned", []))
        scan_result.competitor_details = dict(analysis.get("competitor_details", {}))
        scan_result.analysis_summary = analysis.get("analysis_summary")
