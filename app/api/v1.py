from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from datetime import datetime, timedelta
from typing import Optional
from collections import defaultdict

from app.database import get_db
from app import schemas
from app import models
from app.seed import seed_counties

router = APIRouter()

@router.get('/health', tags=["system"])
async def health_check():
    return {"status": "ok"}

@router.get('/sentiment_data', tags=["sentiment"], summary="Get all analyzed sentiment data")
async def sentiment_data(limit: int = 50, offset: int = 0, db: Session = Depends(get_db)):
    q = db.query(models.Post).order_by(models.Post.created_at_platform.desc())
    total = q.count()
    posts = q.limit(limit).offset(offset).all()
    items = [schemas.PostOut.model_validate(p) for p in posts]
    return schemas.PostsPage(items=items, total=total, limit=limit, offset=offset)

@router.get('/sentiment_by_location/{location}', tags=["sentiment"], summary="Get sentiment breakdown for a location")
async def sentiment_by_location(location: str, db: Session = Depends(get_db)):
    counts = (
        db.query(models.Post.sentiment, func.count(models.Post.id))
        .filter(models.Post.county == location)
        .group_by(models.Post.sentiment)
        .all()
    )
    agg = {s.value if hasattr(s, 'value') else s: c for s, c in counts}
    return {"location": location, "positive": agg.get("positive", 0), "negative": agg.get("negative", 0), "neutral": agg.get("neutral", 0)}

@router.get('/trends', response_model=schemas.TrendsResponse, tags=["analysis"], summary="Get trending keywords")
async def trends(
    days: int = Query(7, description="Number of days to look back"),
    limit: int = Query(10, description="Number of top keywords to return"),
    db: Session = Depends(get_db)
):
    """Get trending keywords from posts with sentiment breakdown."""
    period_start = datetime.utcnow() - timedelta(days=days)

    # Query posts with keywords_json populated
    posts = db.query(models.Post).filter(
        models.Post.created_at_platform >= period_start,
        models.Post.keywords_json.isnot(None)
    ).all()

    # Aggregate keywords
    keyword_counts = defaultdict(lambda: {"count": 0, "positive": 0, "negative": 0, "neutral": 0, "unknown": 0})

    for post in posts:
        if post.keywords_json and isinstance(post.keywords_json, dict):
            keywords = post.keywords_json.get("keywords", [])
            if isinstance(keywords, list):
                for keyword in keywords:
                    keyword_counts[keyword]["count"] += 1
                    sentiment_key = post.sentiment.value if hasattr(post.sentiment, 'value') else str(post.sentiment)
                    keyword_counts[keyword][sentiment_key] += 1

    # Sort by count and take top N
    sorted_keywords = sorted(keyword_counts.items(), key=lambda x: x[1]["count"], reverse=True)[:limit]

    trends_list = [
        schemas.KeywordTrendItem(
            keyword=kw,
            count=data["count"],
            sentiment_breakdown={
                "positive": data["positive"],
                "negative": data["negative"],
                "neutral": data["neutral"],
                "unknown": data["unknown"]
            }
        )
        for kw, data in sorted_keywords
    ]

    return schemas.TrendsResponse(
        trends=trends_list,
        period_start=period_start,
        period_end=datetime.utcnow()
    )

@router.get('/alarms', response_model=schemas.AlarmsPage, tags=["alerts"], summary="Get triggered alarms")
async def alarms(
    limit: int = 50,
    offset: int = 0,
    severity: Optional[models.SeverityEnum] = None,
    db: Session = Depends(get_db)
):
    """Get list of triggered alarms with optional severity filter."""
    q = db.query(models.Alarm).order_by(models.Alarm.triggered_at.desc())

    if severity:
        q = q.filter(models.Alarm.severity == severity)

    total = q.count()
    alarms_list = q.limit(limit).offset(offset).all()
    items = [schemas.AlarmOut.model_validate(a) for a in alarms_list]

    return schemas.AlarmsPage(items=items, total=total, limit=limit, offset=offset)

@router.get('/reports', response_model=schemas.ReportsResponse, tags=["reports"], summary="Get available reports")
async def reports(db: Session = Depends(get_db)):
    """List all generated reports."""
    reports_list = db.query(models.Report).order_by(models.Report.generated_at.desc()).all()
    return schemas.ReportsResponse(reports=[schemas.ReportOut.model_validate(r) for r in reports_list])

# New endpoints for Phase 4

@router.get('/posts/{post_id}', response_model=schemas.PostOut, tags=["posts"], summary="Get a single post by ID")
async def get_post(post_id: str, db: Session = Depends(get_db)):
    """Retrieve a single post by its ID."""
    post = db.query(models.Post).filter(models.Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return schemas.PostOut.model_validate(post)

@router.post('/posts', response_model=schemas.PostOut, tags=["posts"], summary="Create a new post (dev ingestion)")
async def create_post(payload: schemas.PostCreate, db: Session = Depends(get_db)):
    # basic uniqueness check
    exists = db.query(models.Post).filter(
        models.Post.platform == payload.platform,
        models.Post.platform_post_id == payload.platform_post_id,
    ).first()
    if exists:
        raise HTTPException(status_code=409, detail="Post already ingested")
    post = models.Post(
        platform=payload.platform,
        platform_post_id=payload.platform_post_id,
        created_at_platform=payload.created_at_platform,
        raw_text=payload.raw_text,
        clean_text=payload.clean_text,
        language=payload.language,
        sentiment=payload.sentiment,
        sentiment_confidence=payload.sentiment_confidence,
        county=payload.county,
        location_confidence=payload.location_confidence,
        topic_primary_id=payload.topic_primary_id,
        keywords_json=payload.keywords_json,
        is_flagged=payload.is_flagged,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return schemas.PostOut.model_validate(post)

@router.get('/counties', tags=["reference"], summary="Get all counties with post counts")
async def get_counties(db: Session = Depends(get_db)):
    """List all Kenyan counties with post counts."""
    counties = db.query(
        models.County.code,
        models.County.name,
        func.count(models.Post.id).label('post_count')
    ).outerjoin(
        models.Post, models.County.code == models.Post.county
    ).group_by(
        models.County.code, models.County.name
    ).all()

    return {
        "counties": [
            {"code": c.code, "name": c.name, "post_count": c.post_count}
            for c in counties
        ]
    }

@router.get('/topics', tags=["analysis"], summary="Get all discovered topics")
async def get_topics(db: Session = Depends(get_db)):
    """List all identified topics."""
    topics = db.query(models.Topic).order_by(models.Topic.created_at.desc()).all()
    return {"topics": [schemas.TopicOut.model_validate(t) for t in topics]}

# Alarm Rules CRUD

@router.get('/alarm_rules', tags=["alerts"], summary="List all alarm rules")
async def list_alarm_rules(db: Session = Depends(get_db)):
    """Get all alarm rules."""
    rules = db.query(models.AlarmRule).order_by(models.AlarmRule.created_at.desc()).all()
    return {"alarm_rules": [schemas.AlarmRuleOut.model_validate(r) for r in rules]}

@router.post('/alarm_rules', response_model=schemas.AlarmRuleOut, tags=["alerts"], summary="Create a new alarm rule")
async def create_alarm_rule(payload: schemas.AlarmRuleCreate, db: Session = Depends(get_db)):
    """Create a new alarm rule with expression DSL."""
    rule = models.AlarmRule(
        name=payload.name,
        description=payload.description,
        expression=payload.expression,
        severity=payload.severity,
        enabled=payload.enabled,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return schemas.AlarmRuleOut.model_validate(rule)

@router.get('/alarm_rules/{rule_id}', response_model=schemas.AlarmRuleOut, tags=["alerts"], summary="Get a single alarm rule")
async def get_alarm_rule(rule_id: str, db: Session = Depends(get_db)):
    """Retrieve a single alarm rule by ID."""
    rule = db.query(models.AlarmRule).filter(models.AlarmRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Alarm rule not found")
    return schemas.AlarmRuleOut.model_validate(rule)

@router.put('/alarm_rules/{rule_id}', response_model=schemas.AlarmRuleOut, tags=["alerts"], summary="Update an alarm rule")
async def update_alarm_rule(rule_id: str, payload: schemas.AlarmRuleUpdate, db: Session = Depends(get_db)):
    """Update an existing alarm rule."""
    rule = db.query(models.AlarmRule).filter(models.AlarmRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Alarm rule not found")

    # Update only provided fields
    if payload.name is not None:
        rule.name = payload.name
    if payload.description is not None:
        rule.description = payload.description
    if payload.expression is not None:
        rule.expression = payload.expression
    if payload.severity is not None:
        rule.severity = payload.severity
    if payload.enabled is not None:
        rule.enabled = payload.enabled

    db.commit()
    db.refresh(rule)
    return schemas.AlarmRuleOut.model_validate(rule)

@router.delete('/alarm_rules/{rule_id}', tags=["alerts"], summary="Delete an alarm rule")
async def delete_alarm_rule(rule_id: str, db: Session = Depends(get_db)):
    """Delete an alarm rule."""
    rule = db.query(models.AlarmRule).filter(models.AlarmRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Alarm rule not found")

    db.delete(rule)
    db.commit()
    return {"message": "Alarm rule deleted successfully", "rule_id": rule_id}

# Admin endpoints

@router.post('/admin/seed/counties', response_model=schemas.CountySeedResult, tags=["admin"], summary="Seed counties table (idempotent)")
async def seed_counties_endpoint(db: Session = Depends(get_db)):
    inserted, skipped = seed_counties(db)
    return schemas.CountySeedResult(inserted=inserted, skipped=skipped)
