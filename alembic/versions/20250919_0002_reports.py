"""Add reports table

Revision ID: 20250919_0002_reports
Revises: 20250909_0001_baseline
Create Date: 2025-09-19
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "20250919_0002_reports"
down_revision = "20250909_0001_baseline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create report type enum
    reporttypeenum = sa.Enum('weekly', 'monthly', 'custom', name='reporttypeenum')
    reporttypeenum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        'reports',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('report_type', sa.Enum(name='reporttypeenum'), nullable=False),
        sa.Column('period_start', sa.DateTime(timezone=True), nullable=False),
        sa.Column('period_end', sa.DateTime(timezone=True), nullable=False),
        sa.Column('generated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('file_path', sa.String()),
        sa.Column('summary_json', sa.JSON()),
        sa.Column('title', sa.String()),
    )

    # Add index for efficient querying
    op.create_index('idx_reports_period', 'reports', ['period_start', 'period_end'])


def downgrade() -> None:
    op.drop_index('idx_reports_period', table_name='reports')
    op.drop_table('reports')
    op.execute('DROP TYPE IF EXISTS reporttypeenum')
