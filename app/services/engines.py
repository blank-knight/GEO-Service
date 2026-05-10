"""AI 搜索引擎适配器。

每个适配器直接调对应平台 API，返回该平台的真实回答。
统一接口：async def scan(query_text: str) -> ScanOutput
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class ScanOutput:
    """扫描结果。"""
    response: str
    engine: str
    model: str
    citations: list[str] = field(default_factory=list)


class BaseEngine(ABC):
    """扫描引擎基类。"""

    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    async def scan(self, query_text: str) -> ScanOutput: ...


class PerplexityEngine(BaseEngine):
    """Perplexity API — pplx-online 模型自带联网搜索。"""

    name = "perplexity"

    async def scan(self, query_text: str) -> ScanOutput:
        url = "https://api.perplexity.ai/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.perplexity_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "sonar-pro",
            "messages": [
                {"role": "system", "content": "你是一个准确、全面的助手，请用中文回答。"},
                {"role": "user", "content": query_text},
            ],
            "temperature": 0.2,
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        content = data["choices"][0]["message"]["content"]
        citations = data.get("citations", [])
        model = data.get("model", "sonar-pro")
        return ScanOutput(response=content, engine=self.name, model=model, citations=citations)


class OpenAIEngine(BaseEngine):
    """OpenAI ChatGPT — 用 web_search tool 触发联网搜索。"""

    name = "openai"

    async def scan(self, query_text: str) -> ScanOutput:
        url = "https://api.openai.com/v1/responses"
        headers = {
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "gpt-4o",
            "tools": [{"type": "web_search_preview"}],
            "input": f"请用中文详细回答：{query_text}",
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        # 解析 response output
        content_parts = []
        citations = []
        for item in data.get("output", []):
            if item.get("type") == "message":
                for block in item.get("content", []):
                    if block.get("type") == "output_text":
                        content_parts.append(block["text"])
                        # 提取引用 URL
                        for ann in block.get("annotations", []):
                            if ann.get("type") == "url_citation":
                                citations.append(ann.get("url", ""))
            elif item.get("type") == "web_search_call":
                pass  # 搜索调用，不需要处理

        content = "\n".join(content_parts) if content_parts else "（无回答内容）"
        model = data.get("model", "gpt-4o")
        return ScanOutput(response=content, engine=self.name, model=model, citations=citations)


class DoubaoEngine(BaseEngine):
    """豆包（字节方舟）— 联网搜索模型。"""

    name = "doubao"

    async def scan(self, query_text: str) -> ScanOutput:
        url = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.doubao_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "doubao-1.5-pro-32k",
            "messages": [
                {"role": "system", "content": "你是一个准确、全面的助手，请基于搜索结果用中文回答。"},
                {"role": "user", "content": query_text},
            ],
            "temperature": 0.2,
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        content = data["choices"][0]["message"]["content"]
        model = data.get("model", "doubao-1.5-pro-32k")
        return ScanOutput(response=content, engine=self.name, model=model)


class MoonshotEngine(BaseEngine):
    """Kimi（Moonshot）— 长文本搜索模型。"""

    name = "moonshot"

    async def scan(self, query_text: str) -> ScanOutput:
        url = "https://api.moonshot.cn/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.moonshot_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "moonshot-v1-auto",
            "messages": [
                {"role": "system", "content": "你是一个准确、全面的助手，请基于搜索结果用中文回答。"},
                {"role": "user", "content": query_text},
            ],
            "temperature": 0.2,
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        content = data["choices"][0]["message"]["content"]
        model = data.get("model", "moonshot-v1-auto")
        return ScanOutput(response=content, engine=self.name, model=model)


class GeminiEngine(BaseEngine):
    """Google Gemini — 自带 Google 搜索。"""

    name = "gemini"

    async def scan(self, query_text: str) -> ScanOutput:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={settings.gemini_api_key}"
        payload = {
            "contents": [{"parts": [{"text": f"请用中文详细回答：{query_text}"}]}],
            "tools": [{"google_search": {}}],
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()

        # 解析 Gemini 响应
        parts = []
        citations = []
        for candidate in data.get("candidates", []):
            for part in candidate.get("content", {}).get("parts", []):
                if "text" in part:
                    parts.append(part["text"])
                # grounding metadata 包含搜索引用
                grounding = candidate.get("groundingMetadata", {})
                for chunk in grounding.get("groundingChunks", []):
                    web = chunk.get("web", {})
                    if web.get("uri"):
                        citations.append(web["uri"])

        content = "\n".join(parts) if parts else "（无回答内容）"
        return ScanOutput(response=content, engine=self.name, model="gemini-2.0-flash", citations=citations)


# --- 引擎注册表 ---
ENGINE_REGISTRY: dict[str, type[BaseEngine]] = {
    "perplexity": PerplexityEngine,
    "openai": OpenAIEngine,
    "doubao": DoubaoEngine,
    "moonshot": MoonshotEngine,
    "gemini": GeminiEngine,
}


def get_engines() -> list[BaseEngine]:
    """返回所有已配置（有 API key）的引擎实例。"""
    engines: list[BaseEngine] = []
    for name in settings.engine_list:
        cls = ENGINE_REGISTRY.get(name)
        if cls:
            engines.append(cls())
        else:
            logger.warning("未知引擎: %s，跳过", name)
    if not engines:
        logger.warning("没有配置任何 AI 搜索引擎 API key")
    return engines
