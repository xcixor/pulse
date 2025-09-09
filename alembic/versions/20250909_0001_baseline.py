"""baseline schema

Revision ID: 20250909_0001_baseline
Revises: 
Create Date: 2025-09-09
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "20250909_0001_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # enums
    sentiment_enum = sa.Enum('positive','negative','neutral','unknown', name='sentimentenum')
    severity_enum = sa.Enum('low','medium','high','critical', name='severityenum')
    labeltaskstatus = sa.Enum('pending','in_progress','completed', name='labeltaskstatus')
    modeltypeenum = sa.Enum('sentiment','topic','location_ner', name='modeltypeenum')

    sentiment_enum.create(op.get_bind(), checkfirst=True)
    severity_enum.create(op.get_bind(), checkfirst=True)
    labeltaskstatus.create(op.get_bind(), checkfirst=True)
    modeltypeenum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        'counties',
        sa.Column('code', sa.String(), primary_key=True),
        sa.Column('name', sa.String(), nullable=False, unique=True),
    )

    op.create_table(
        'model_versions',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('model_type', sa.Enum(name='modeltypeenum'), nullable=False),
        sa.Column('version_tag', sa.String(), nullable=False),
        sa.Column('artifact_path', sa.String()),
        sa.Column('metrics', sa.JSON()),
        sa.Column('trained_at', sa.DateTime(timezone=True)),
        sa.Column('notes', sa.Text()),
    )

    op.create_table(
        'topics',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('label', sa.String(), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('keywords', sa.JSON()),
        sa.Column('model_version_id', sa.String(), sa.ForeignKey('model_versions.id')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        'posts',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('platform', sa.String(), nullable=False),
        sa.Column('platform_post_id', sa.String(), nullable=False),
        sa.Column('created_at_platform', sa.DateTime(timezone=True), nullable=False),
        sa.Column('ingested_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('raw_text', sa.Text(), nullable=False),
        sa.Column('clean_text', sa.Text()),
        sa.Column('language', sa.String(length=16)),
        sa.Column('sentiment', sa.Enum(name='sentimentenum'), nullable=False),
        sa.Column('sentiment_confidence', sa.Float()),
        sa.Column('county', sa.String(), sa.ForeignKey('counties.code')),
        sa.Column('location_confidence', sa.Float()),
        sa.Column('topic_primary_id', sa.String(), sa.ForeignKey('topics.id')),
        sa.Column('keywords_json', sa.JSON()),
        sa.Column('is_flagged', sa.Boolean(), nullable=False),
        sa.Column('search_vector', sa.Text()),
        sa.UniqueConstraint('platform','platform_post_id', name='uq_platform_post'),
    )
    op.create_index('idx_posts_created_at', 'posts', ['created_at_platform'])
    op.create_index('idx_posts_sentiment', 'posts', ['sentiment'])
    op.create_index('idx_posts_county_created', 'posts', ['county','created_at_platform'])

    op.create_table(
        'alarm_rules',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('expression', sa.JSON(), nullable=False),
        sa.Column('severity', sa.Enum(name='severityenum'), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        'alarms',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('rule_id', sa.String(), sa.ForeignKey('alarm_rules.id'), nullable=False),
        sa.Column('post_id', sa.String(), sa.ForeignKey('posts.id'), nullable=False),
        sa.Column('triggered_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('matched_context', sa.JSON()),
        sa.Column('severity', sa.Enum(name='severityenum')),
    )

    op.create_table(
        'label_tasks',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('status', sa.Enum(name='labeltaskstatus'), nullable=False),
        sa.Column('sampling_strategy', sa.String()),
        sa.Column('assigned_to', sa.String()),
    )

    op.create_table(
        'label_items',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('task_id', sa.String(), sa.ForeignKey('label_tasks.id'), nullable=False),
        sa.Column('post_id', sa.String(), sa.ForeignKey('posts.id'), nullable=False),
        sa.Column('gold_sentiment', sa.Enum(name='sentimentenum')),
        sa.Column('gold_topics', sa.JSON()),
        sa.Column('annotator_id', sa.String()),
        sa.Column('labeled_at', sa.DateTime(timezone=True)),
        sa.UniqueConstraint('task_id','post_id', name='uq_task_post'),
    )


def downgrade() -> None:
    op.drop_table('label_items')
    op.drop_table('label_tasks')
    op.drop_table('alarms')
    op.drop_table('alarm_rules')
    op.drop_index('idx_posts_county_created', table_name='posts')
    op.drop_index('idx_posts_sentiment', table_name='posts')
    op.drop_index('idx_posts_created_at', table_name='posts')
    op.drop_table('posts')
    op.drop_table('topics')
    op.drop_table('model_versions')
    op.drop_table('counties')
    op.execute('DROP TYPE IF EXISTS sentimentenum')
    op.execute('DROP TYPE IF EXISTS severityenum')
    op.execute('DROP TYPE IF EXISTS labeltaskstatus')
    op.execute('DROP TYPE IF EXISTS modeltypeenum')
