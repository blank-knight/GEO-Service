from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

QueryCategory = Literal["discovery", "comparison", "method", "trust"]
ContentStatus = Literal["draft", "reviewed", "published"]
Priority = Literal["low", "medium", "high"]
Sentiment = Literal["positive", "neutral", "negative", "unknown"]


class BrandBase(BaseModel):
    name: str
    aliases: list[str] = Field(default_factory=list)
    competitors: list[str] = Field(default_factory=list)
    industry: str | None = None
    website: str | None = None


class BrandCreate(BrandBase):
    pass


class BrandUpdate(BaseModel):
    name: str | None = None
    aliases: list[str] | None = None
    competitors: list[str] | None = None
    industry: str | None = None
    website: str | None = None


class BrandResponse(BrandBase):
    id: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class QueryBase(BaseModel):
    brand_id: str
    text: str
    category: QueryCategory
    language: str = "zh"
    enabled: bool = True


class QueryCreate(QueryBase):
    pass


class QueryUpdate(BaseModel):
    text: str | None = None
    category: QueryCategory | None = None
    language: str | None = None
    enabled: bool | None = None


class QueryResponse(QueryBase):
    id: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GenerateQueriesRequest(BaseModel):
    brand_id: str
    count_per_category: int = Field(default=3, ge=1, le=10)
    language: str = "zh"


class ScanResultBase(BaseModel):
    brand_id: str
    query_id: str | None = None
    query_text: str
    search_engine: str = "tavily"
    ai_model: str
    ai_response: str
    brand_mentioned: bool = False
    mention_count: int = 0
    sentiment: Sentiment | str | None = None
    competitors_mentioned: list[str] = Field(default_factory=list)
    competitor_details: dict[str, Any] = Field(default_factory=dict)
    analysis_summary: str | None = None


class ScanResultCreate(ScanResultBase):
    pass


class ScanResultUpdate(BaseModel):
    brand_mentioned: bool | None = None
    mention_count: int | None = None
    sentiment: Sentiment | str | None = None
    competitors_mentioned: list[str] | None = None
    competitor_details: dict[str, Any] | None = None
    analysis_summary: str | None = None


class ScanResultResponse(ScanResultBase):
    id: str
    scanned_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ScanTriggerRequest(BaseModel):
    brand_id: str | None = None
    query_id: str | None = None
    analyze: bool = True


class ContentGapBase(BaseModel):
    brand_id: str
    gap_type: str
    description: str
    priority: Priority | str
    suggested_action: str


class ContentGapCreate(ContentGapBase):
    pass


class ContentGapUpdate(BaseModel):
    gap_type: str | None = None
    description: str | None = None
    priority: Priority | str | None = None
    suggested_action: str | None = None


class ContentGapResponse(ContentGapBase):
    id: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GeneratedContentBase(BaseModel):
    brand_id: str
    gap_id: str | None = None
    title: str
    content: str
    target_platform: str
    status: ContentStatus | str = "draft"


class GeneratedContentCreate(GeneratedContentBase):
    pass


class GeneratedContentUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    target_platform: str | None = None
    status: ContentStatus | str | None = None


class GeneratedContentResponse(GeneratedContentBase):
    id: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GenerateContentRequest(BaseModel):
    gap_id: str
    target_platform: str = "知乎"
