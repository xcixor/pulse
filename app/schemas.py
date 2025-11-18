from __future__ import annotations

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field

from .models import SentimentEnum, SeverityEnum, LabelTaskStatus, ReportTypeEnum


class PostBase(BaseModel):
    platform: str
    platform_post_id: str
    raw_text: str
    clean_text: Optional[str] = None
    language: Optional[str] = None
    sentiment: Optional[SentimentEnum] = SentimentEnum.unknown
    sentiment_confidence: Optional[float] = None
    county: Optional[str] = None
    location_confidence: Optional[float] = None
    topic_primary_id: Optional[str] = None
    keywords_json: Optional[dict] = None
    is_flagged: bool = False


class PostCreate(PostBase):
    created_at_platform: datetime = Field(..., description="Original platform timestamp (timezone aware preferred)")


class PostOut(PostBase):
    id: str
    created_at_platform: datetime
    ingested_at: datetime

    model_config = {"from_attributes": True}


class PostsPage(BaseModel):
    items: List[PostOut]
    total: int
    limit: int
    offset: int


class CountySeedResult(BaseModel):
    inserted: int
    skipped: int


# County schemas
class CountyOut(BaseModel):
    code: str
    name: str
    post_count: Optional[int] = 0

    model_config = {"from_attributes": True}


# Topic schemas
class TopicOut(BaseModel):
    id: str
    label: str
    description: Optional[str] = None
    keywords: Optional[list] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# Trends schemas
class KeywordTrendItem(BaseModel):
    keyword: str
    count: int
    sentiment_breakdown: dict  # e.g., {"positive": 10, "negative": 5, "neutral": 3}


class TrendsResponse(BaseModel):
    trends: List[KeywordTrendItem]
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None


# Alarm Rule schemas
class AlarmRuleCreate(BaseModel):
    name: str
    description: Optional[str] = None
    expression: dict  # JSON DSL expression
    severity: SeverityEnum = SeverityEnum.medium
    enabled: bool = True


class AlarmRuleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    expression: Optional[dict] = None
    severity: Optional[SeverityEnum] = None
    enabled: Optional[bool] = None


class AlarmRuleOut(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    expression: dict
    severity: SeverityEnum
    enabled: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Alarm schemas
class AlarmOut(BaseModel):
    id: str
    rule_id: str
    post_id: str
    triggered_at: datetime
    matched_context: Optional[dict] = None
    severity: Optional[SeverityEnum] = None

    model_config = {"from_attributes": True}


class AlarmsPage(BaseModel):
    items: List[AlarmOut]
    total: int
    limit: int
    offset: int


# Report schemas
class ReportOut(BaseModel):
    id: str
    report_type: ReportTypeEnum
    period_start: datetime
    period_end: datetime
    generated_at: datetime
    file_path: Optional[str] = None
    summary_json: Optional[dict] = None
    title: Optional[str] = None

    model_config = {"from_attributes": True}


class ReportsResponse(BaseModel):
    reports: List[ReportOut]

