from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置，从环境变量或 .env 文件读取。"""

    # --- 通用 LLM（用于分析、内容生成等内部任务） ---
    llm_api_key: str = Field(default="", alias="LLM_API_KEY")
    llm_base_url: str = Field(default="https://api.openai.com/v1", alias="LLM_BASE_URL")
    llm_model: str = Field(default="gpt-4o-mini", alias="LLM_MODEL")

    # --- Tavily（保留作为辅助数据源 / fallback） ---
    tavily_api_key: str = Field(default="", alias="TAVILY_API_KEY")

    # --- AI 搜索平台 API Keys ---
    perplexity_api_key: str = Field(default="", alias="PERPLEXITY_API_KEY")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    doubao_api_key: str = Field(default="", alias="DOUBAO_API_KEY")
    moonshot_api_key: str = Field(default="", alias="MOONSHOT_API_KEY")
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")

    # --- 扫描配置 ---
    enabled_engines: str = Field(
        default="perplexity,openai,doubao,moonshot,gemini",
        alias="ENABLED_ENGINES",
    )
    scan_concurrency: int = Field(default=3, alias="SCAN_CONCURRENCY")

    # --- 通用 ---
    geo_db_path: str = Field(default="./data/geo.db", alias="GEO_DB_PATH")
    scan_schedule_hour: int = Field(default=8, alias="SCAN_SCHEDULE_HOUR")
    scan_schedule_minute: int = Field(default=0, alias="SCAN_SCHEDULE_MINUTE")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def database_url(self) -> str:
        db_path = Path(self.geo_db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite+aiosqlite:///{db_path}"

    @property
    def llm_chat_completions_url(self) -> str:
        return f"{self.llm_base_url.rstrip('/')}/chat/completions"

    @property
    def engine_list(self) -> list[str]:
        """返回已启用且有 API key 的引擎列表。"""
        key_map = {
            "perplexity": self.perplexity_api_key,
            "openai": self.openai_api_key,
            "doubao": self.doubao_api_key,
            "moonshot": self.moonshot_api_key,
            "gemini": self.gemini_api_key,
        }
        configured = [e.strip() for e in self.enabled_engines.split(",") if e.strip()]
        return [e for e in configured if key_map.get(e)]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
