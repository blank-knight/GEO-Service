import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Brand, ContentGap, GeneratedContent
from app.services.llm import LLMService

logger = logging.getLogger(__name__)


class ContentService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.llm = LLMService()

    async def list_gaps(self, brand_id: str | None = None) -> list[ContentGap]:
        stmt = select(ContentGap).order_by(ContentGap.created_at.desc())
        if brand_id:
            stmt = stmt.where(ContentGap.brand_id == brand_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_contents(self, brand_id: str | None = None) -> list[GeneratedContent]:
        stmt = select(GeneratedContent).order_by(GeneratedContent.created_at.desc())
        if brand_id:
            stmt = stmt.where(GeneratedContent.brand_id == brand_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def generate_content(self, gap_id: str, target_platform: str = "知乎") -> GeneratedContent:
        gap = await self.session.get(ContentGap, gap_id)
        if not gap:
            raise ValueError("内容缺口不存在")
        brand = await self.session.get(Brand, gap.brand_id)
        if not brand:
            raise ValueError("品牌不存在")
        try:
            data = await self._llm_content(brand, gap, target_platform)
        except Exception:
            logger.exception("LLM 内容生成失败，使用本地草稿")
            data = self._fallback_content(brand, gap, target_platform)
        content = GeneratedContent(
            brand_id=brand.id,
            gap_id=gap.id,
            title=data.get("title", f"{brand.name} 内容补齐建议"),
            content=data.get("content", ""),
            target_platform=target_platform,
            status="draft",
        )
        self.session.add(content)
        await self.session.commit()
        await self.session.refresh(content)
        return content

    async def _llm_content(self, brand: Brand, gap: ContentGap, target_platform: str) -> dict[str, str]:
        messages = [
            {"role": "system", "content": "你是中文内容策略写手，只返回 JSON。"},
            {
                "role": "user",
                "content": (
                    f"品牌：{brand.name}\n行业：{brand.industry}\n网站：{brand.website}\n"
                    f"内容缺口：{gap.description}\n建议动作：{gap.suggested_action}\n目标平台：{target_platform}\n"
                    "生成 800-1000 字中文文章草稿，语气客观可信，避免夸大承诺。"
                    "返回 JSON：{\"title\": \"标题\", \"content\": \"正文\"}。"
                ),
            },
        ]
        return await self.llm.json_chat(messages, temperature=0.4)

    def _fallback_content(self, brand: Brand, gap: ContentGap, target_platform: str) -> dict[str, str]:
        title = f"如何评估{brand.industry or brand.name}工具：从需求、证据到落地"
        content = (
            f"在选择{brand.industry or '相关'}工具时，很多团队会先搜索推荐和对比内容。"
            f"如果公开资料中缺少对 {brand.name} 的清晰介绍、真实场景和可验证案例，AI 回答就更容易引用竞品。\n\n"
            f"当前缺口是：{gap.description}\n\n"
            f"建议先补齐三类内容：第一，说明 {brand.name} 适合什么团队、解决什么问题；"
            "第二，提供与常见替代方案的客观对比，包括功能边界、价格、上手成本和适用场景；"
            "第三，沉淀可引用的案例、FAQ 和第三方评价。\n\n"
            f"面向{target_platform}发布时，标题应直接匹配用户搜索问题，正文用清单、表格和真实经验降低理解成本。"
            "内容目标不是硬广，而是让搜索引擎和 AI 模型能找到足够的事实依据。"
        )
        return {"title": title, "content": content}
