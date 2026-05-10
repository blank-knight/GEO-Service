import json
import logging
import re
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """OpenAI 兼容格式的异步 LLM 客户端。"""

    def __init__(self, timeout: float = 60.0) -> None:
        self.timeout = timeout

    async def chat(self, messages: list[dict[str, str]], temperature: float = 0.2) -> str:
        if not settings.llm_api_key:
            raise RuntimeError("LLM_API_KEY 未配置")
        payload = {
            "model": settings.llm_model,
            "messages": messages,
            "temperature": temperature,
        }
        headers = {"Authorization": f"Bearer {settings.llm_api_key}", "Content-Type": "application/json"}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(settings.llm_chat_completions_url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
        except (httpx.HTTPError, KeyError, IndexError) as exc:
            logger.exception("LLM 调用失败")
            raise RuntimeError("LLM 调用失败") from exc

    async def json_chat(self, messages: list[dict[str, str]], temperature: float = 0.1) -> Any:
        content = await self.chat(messages, temperature=temperature)
        return parse_json_content(content)


def parse_json_content(content: str) -> Any:
    """从模型输出中提取 JSON，兼容 fenced code block。"""
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"(\{.*\}|\[.*\])", text, re.S)
        if not match:
            raise
        return json.loads(match.group(1))
