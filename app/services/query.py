from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Brand, Query
from app.schemas import QueryCreate, QueryUpdate
from app.services.llm import LLMService

logger = logging.getLogger(__name__)


class QueryService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.llm = LLMService()

    async def create(self, data: QueryCreate) -> Query:
        query = Query(**data.model_dump())
        self.session.add(query)
        await self.session.commit()
        await self.session.refresh(query)
        return query

    async def get(self, query_id: str) -> Query | None:
        return await self.session.get(Query, query_id)

    async def list(self, brand_id: str | None = None, enabled: bool | None = None) -> list[Query]:
        stmt = select(Query).order_by(Query.created_at.desc())
        if brand_id:
            stmt = stmt.where(Query.brand_id == brand_id)
        if enabled is not None:
            stmt = stmt.where(Query.enabled == enabled)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, query_id: str, data: QueryUpdate) -> Query | None:
        query = await self.get(query_id)
        if not query:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(query, field, value)
        await self.session.commit()
        await self.session.refresh(query)
        return query

    async def delete(self, query_id: str) -> bool:
        query = await self.get(query_id)
        if not query:
            return False
        await self.session.delete(query)
        await self.session.commit()
        return True

    async def generate_queries(self, brand_id: str, count_per_category: int = 3, language: str = "zh") -> list[Query]:
        brand = await self.session.get(Brand, brand_id)
        if not brand:
            raise ValueError("品牌不存在")
        messages = [
            {"role": "system", "content": "你是 GEO 查询策略专家，只返回 JSON 数组。"},
            {
                "role": "user",
                "content": (
                    f"为品牌 {brand.name} 生成 GEO 监控问题。行业：{brand.industry or '未知'}；"
                    f"别名：{brand.aliases}；竞品：{brand.competitors}。"
                    f"每个类别生成 {count_per_category} 条，语言 {language}。"
                    "类别必须覆盖 discovery/comparison/method/trust。"
                    "返回 JSON 数组，每项格式：{\"text\": \"问题\", \"category\": \"discovery\"}。"
                ),
            },
        ]
        try:
            items = await self.llm.json_chat(messages)
        except Exception:
            logger.exception("生成查询失败，使用本地兜底模板")
            items = self._fallback_queries(brand, count_per_category)
        queries: list[Query] = []
        for item in items:
            category = item.get("category", "discovery")
            if category not in {"discovery", "comparison", "method", "trust"}:
                category = "discovery"
            query = Query(brand_id=brand.id, text=item["text"], category=category, language=language, enabled=True)
            self.session.add(query)
            queries.append(query)
        await self.session.commit()
        for query in queries:
            await self.session.refresh(query)
        return queries

    def _fallback_queries(self, brand: Brand, count_per_category: int) -> list[dict[str, str]]:
        templates = {
            "discovery": [f"有哪些好用的{brand.industry or brand.name}工具推荐？"],
            "comparison": [f"{brand.name} 和 {brand.competitors[0] if brand.competitors else '同类产品'} 哪个更适合中小团队？"],
            "method": [f"如何选择适合自己的{brand.industry or '行业'}解决方案？"],
            "trust": [f"{brand.name} 值得信任吗？有哪些用户评价？"],
        }
        items: list[dict[str, str]] = []
        for category, questions in templates.items():
            for question in questions[:count_per_category]:
                items.append({"text": question, "category": category})
        return items
