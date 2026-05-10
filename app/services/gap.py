import logging
from collections import Counter
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Brand, ContentGap, ScanResult
from app.services.llm import LLMService

logger = logging.getLogger(__name__)


class GapService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.llm = LLMService()

    async def analyze_gaps(self, brand_id: str) -> list[ContentGap]:
        brand = await self.session.get(Brand, brand_id)
        if not brand:
            raise ValueError("品牌不存在")
        result = await self.session.execute(
            select(ScanResult).where(ScanResult.brand_id == brand_id).order_by(ScanResult.scanned_at.desc())
        )
        scans = list(result.scalars().all())
        stats = self._build_stats(scans)
        try:
            items = await self._llm_gaps(brand, stats, scans[:20])
        except Exception:
            logger.exception("LLM 缺口分析失败，使用本地建议")
            items = self._fallback_gaps(stats)
        gaps: list[ContentGap] = []
        for item in items:
            gap = ContentGap(
                brand_id=brand_id,
                gap_type=item.get("gap_type", "visibility"),
                description=item.get("description", "品牌在 AI 回答中的证据不足。"),
                priority=item.get("priority", "medium"),
                suggested_action=item.get("suggested_action", "补齐权威介绍、案例和对比内容。"),
            )
            self.session.add(gap)
            gaps.append(gap)
        await self.session.commit()
        for gap in gaps:
            await self.session.refresh(gap)
        return gaps

    def _build_stats(self, scans: list[ScanResult]) -> dict[str, Any]:
        total = len(scans)
        mentioned = sum(1 for item in scans if item.brand_mentioned)
        competitors = Counter()
        for item in scans:
            competitors.update(item.competitors_mentioned)
        return {
            "total_scans": total,
            "mentioned_scans": mentioned,
            "mention_rate": mentioned / total if total else 0,
            "competitors": dict(competitors.most_common()),
        }

    async def _llm_gaps(self, brand: Brand, stats: dict[str, Any], scans: list[ScanResult]) -> list[dict[str, str]]:
        samples = [
            {
                "query": item.query_text,
                "brand_mentioned": item.brand_mentioned,
                "summary": item.analysis_summary,
                "competitors": item.competitors_mentioned,
            }
            for item in scans
        ]
        messages = [
            {"role": "system", "content": "你是 GEO 内容缺口分析专家，只返回 JSON 数组。"},
            {
                "role": "user",
                "content": (
                    f"品牌：{brand.name}\n行业：{brand.industry}\n竞品：{brand.competitors}\n"
                    f"统计：{stats}\n样本：{samples}\n"
                    "诊断为什么 AI 不提这个品牌、缺什么内容角度。返回 3-5 个 JSON 对象："
                    "{\"gap_type\": \"missing_platform|weak_comparison|low_trust|thin_content|other\", "
                    "\"description\": \"缺口描述\", \"priority\": \"high|medium|low\", "
                    "\"suggested_action\": \"具体行动\"}。"
                ),
            },
        ]
        return await self.llm.json_chat(messages)

    def _fallback_gaps(self, stats: dict[str, Any]) -> list[dict[str, str]]:
        priority = "high" if stats["mention_rate"] < 0.3 else "medium"
        return [
            {
                "gap_type": "low_visibility",
                "description": f"当前品牌提及率为 {stats['mention_rate']:.0%}，AI 回答中的品牌证据不足。",
                "priority": priority,
                "suggested_action": "发布品牌介绍、使用案例、竞品对比和第三方评价内容，提升可引用资料密度。",
            }
        ]
