import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy import JSON as SAJSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Brand(Base):
    __tablename__ = "brands"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    aliases: Mapped[list[str]] = mapped_column(SAJSON, default=list, nullable=False)
    competitors: Mapped[list[str]] = mapped_column(SAJSON, default=list, nullable=False)
    industry: Mapped[str | None] = mapped_column(String(255))
    website: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    queries: Mapped[list["Query"]] = relationship(back_populates="brand", cascade="all, delete-orphan")
    scan_results: Mapped[list["ScanResult"]] = relationship(back_populates="brand", cascade="all, delete-orphan")
    content_gaps: Mapped[list["ContentGap"]] = relationship(back_populates="brand", cascade="all, delete-orphan")
    generated_contents: Mapped[list["GeneratedContent"]] = relationship(back_populates="brand", cascade="all, delete-orphan")


class Query(Base):
    __tablename__ = "queries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    brand_id: Mapped[str] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False, index=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    language: Mapped[str] = mapped_column(String(20), default="zh", nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    brand: Mapped[Brand] = relationship(back_populates="queries")
    scan_results: Mapped[list["ScanResult"]] = relationship(back_populates="query", cascade="all, delete-orphan")


class ScanResult(Base):
    __tablename__ = "scan_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    brand_id: Mapped[str] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False, index=True)
    query_id: Mapped[str | None] = mapped_column(ForeignKey("queries.id", ondelete="SET NULL"), index=True)
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    search_engine: Mapped[str] = mapped_column(String(100), default="tavily", nullable=False)
    ai_model: Mapped[str] = mapped_column(String(100), nullable=False)
    ai_response: Mapped[str] = mapped_column(Text, nullable=False)
    brand_mentioned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mention_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sentiment: Mapped[str | None] = mapped_column(String(50))
    competitors_mentioned: Mapped[list[str]] = mapped_column(SAJSON, default=list, nullable=False)
    competitor_details: Mapped[dict[str, Any]] = mapped_column(SAJSON, default=dict, nullable=False)
    analysis_summary: Mapped[str | None] = mapped_column(Text)
    scanned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    brand: Mapped[Brand] = relationship(back_populates="scan_results")
    query: Mapped[Query | None] = relationship(back_populates="scan_results")


class ContentGap(Base):
    __tablename__ = "content_gaps"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    brand_id: Mapped[str] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False, index=True)
    gap_type: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(50), nullable=False)
    suggested_action: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    brand: Mapped[Brand] = relationship(back_populates="content_gaps")
    generated_contents: Mapped[list["GeneratedContent"]] = relationship(back_populates="gap", cascade="all, delete-orphan")


class GeneratedContent(Base):
    __tablename__ = "generated_contents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    brand_id: Mapped[str] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False, index=True)
    gap_id: Mapped[str | None] = mapped_column(ForeignKey("content_gaps.id", ondelete="SET NULL"), index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    target_platform: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="draft", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    brand: Mapped[Brand] = relationship(back_populates="generated_contents")
    gap: Mapped[ContentGap | None] = relationship(back_populates="generated_contents")
