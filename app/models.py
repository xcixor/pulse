from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Column,
    String,
    DateTime,
    Enum,
    ForeignKey,
    Boolean,
    Float,
    JSON,
    UniqueConstraint,
    Text,
    Integer,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship, Mapped, mapped_column

from .database import Base


def _uuid_pk():  # helper for cross-db UUID
    return str(uuid.uuid4())


class SentimentEnum(str, enum.Enum):
    positive = "positive"
    negative = "negative"
    neutral = "neutral"
    unknown = "unknown"


class SeverityEnum(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class LabelTaskStatus(str, enum.Enum):
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"


class ModelTypeEnum(str, enum.Enum):
    sentiment = "sentiment"
    topic = "topic"
    location_ner = "location_ner"


class ReportTypeEnum(str, enum.Enum):
    weekly = "weekly"
    monthly = "monthly"
    custom = "custom"


class County(Base):
    __tablename__ = "counties"

    code: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False, unique=True)

    posts: Mapped[list["Post"]] = relationship("Post", back_populates="county_rel")


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid_pk)
    model_type: Mapped[ModelTypeEnum] = mapped_column(Enum(ModelTypeEnum), nullable=False)
    version_tag: Mapped[str] = mapped_column(String, nullable=False)
    artifact_path: Mapped[Optional[str]] = mapped_column(String)
    metrics: Mapped[Optional[dict]] = mapped_column(JSON)
    trained_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    notes: Mapped[Optional[str]] = mapped_column(Text)


class Topic(Base):
    __tablename__ = "topics"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid_pk)
    label: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    keywords: Mapped[Optional[list]] = mapped_column(JSON)
    model_version_id: Mapped[Optional[str]] = mapped_column(ForeignKey("model_versions.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class Post(Base):
    __tablename__ = "posts"
    __table_args__ = (
        UniqueConstraint("platform", "platform_post_id", name="uq_platform_post"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid_pk)
    platform: Mapped[str] = mapped_column(String, nullable=False)
    platform_post_id: Mapped[str] = mapped_column(String, nullable=False)
    created_at_platform: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    clean_text: Mapped[Optional[str]] = mapped_column(Text)
    language: Mapped[Optional[str]] = mapped_column(String(16))
    sentiment: Mapped[SentimentEnum] = mapped_column(Enum(SentimentEnum), default=SentimentEnum.unknown, nullable=False)
    sentiment_confidence: Mapped[Optional[float]] = mapped_column(Float)
    county: Mapped[Optional[str]] = mapped_column(ForeignKey("counties.code"))
    location_confidence: Mapped[Optional[float]] = mapped_column(Float)
    topic_primary_id: Mapped[Optional[str]] = mapped_column(ForeignKey("topics.id"))
    keywords_json: Mapped[Optional[dict]] = mapped_column(JSON)
    is_flagged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Placeholder for future full-text; using plain text for compatibility across SQLite/Postgres
    search_vector: Mapped[Optional[str]] = mapped_column(Text)

    county_rel: Mapped[Optional[County]] = relationship("County", back_populates="posts")


class AlarmRule(Base):
    __tablename__ = "alarm_rules"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid_pk)
    name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    expression: Mapped[dict] = mapped_column(JSON, nullable=False)  # DSL
    severity: Mapped[SeverityEnum] = mapped_column(Enum(SeverityEnum), nullable=False, default=SeverityEnum.medium)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)


class Alarm(Base):
    __tablename__ = "alarms"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid_pk)
    rule_id: Mapped[str] = mapped_column(ForeignKey("alarm_rules.id"), nullable=False)
    post_id: Mapped[str] = mapped_column(ForeignKey("posts.id"), nullable=False)
    triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    matched_context: Mapped[Optional[dict]] = mapped_column(JSON)
    severity: Mapped[Optional[SeverityEnum]] = mapped_column(Enum(SeverityEnum))


class LabelTask(Base):
    __tablename__ = "label_tasks"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid_pk)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    status: Mapped[LabelTaskStatus] = mapped_column(Enum(LabelTaskStatus), default=LabelTaskStatus.pending, nullable=False)
    sampling_strategy: Mapped[Optional[str]] = mapped_column(String)
    assigned_to: Mapped[Optional[str]] = mapped_column(String)


class LabelItem(Base):
    __tablename__ = "label_items"
    __table_args__ = (
        UniqueConstraint("task_id", "post_id", name="uq_task_post"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid_pk)
    task_id: Mapped[str] = mapped_column(ForeignKey("label_tasks.id"), nullable=False)
    post_id: Mapped[str] = mapped_column(ForeignKey("posts.id"), nullable=False)
    gold_sentiment: Mapped[Optional[SentimentEnum]] = mapped_column(Enum(SentimentEnum))
    gold_topics: Mapped[Optional[dict]] = mapped_column(JSON)  # list/structure of topic labels
    annotator_id: Mapped[Optional[str]] = mapped_column(String)
    labeled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid_pk)
    report_type: Mapped[ReportTypeEnum] = mapped_column(Enum(ReportTypeEnum), nullable=False)
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    file_path: Mapped[Optional[str]] = mapped_column(String)
    summary_json: Mapped[Optional[dict]] = mapped_column(JSON)  # key metrics, stats
    title: Mapped[Optional[str]] = mapped_column(String)
