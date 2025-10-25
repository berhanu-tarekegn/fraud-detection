"""Initial schema

Revision ID: 001
Revises: 
Create Date: 2025-10-19 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Rules tables
    op.create_table(
        'rule_registry',
        sa.Column('rule_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('owner', sa.Text(), nullable=False),
        sa.Column('tenant_scope', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('status', sa.Text(), nullable=False),
        sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.CheckConstraint("status IN ('draft', 'published', 'paused')", name='rule_registry_status_check'),
        sa.PrimaryKeyConstraint('rule_id')
    )
    
    op.create_table(
        'rule_versions',
        sa.Column('rule_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('dsl', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('jsonlogic', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_by', sa.Text(), nullable=False),
        sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.ForeignKeyConstraint(['rule_id'], ['rule_registry.rule_id'], ),
        sa.PrimaryKeyConstraint('rule_id', 'version')
    )
    
    op.create_table(
        'rule_schedules',
        sa.Column('rule_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('mode', sa.Text(), nullable=False),
        sa.Column('cron_expr', sa.Text(), nullable=True),
        sa.Column('timezone', sa.Text(), nullable=True),
        sa.Column('backfill_window', sa.Text(), nullable=True),
        sa.Column('max_runtime_s', sa.Integer(), nullable=True),
        sa.CheckConstraint("mode IN ('cron', 'event', 'on_demand')", name='rule_schedules_mode_check'),
        sa.PrimaryKeyConstraint('rule_id', 'version')
    )
    
    # Executions table
    op.create_table(
        'rule_executions',
        sa.Column('execution_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('rule_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('version', sa.Integer(), nullable=True),
        sa.Column('trigger_type', sa.Text(), nullable=True),
        sa.Column('scheduled_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('started_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('ended_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('status', sa.Text(), nullable=True),
        sa.Column('stats_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.CheckConstraint("status IN ('queued', 'running', 'succeeded', 'failed', 'canceled')", name='rule_executions_status_check'),
        sa.PrimaryKeyConstraint('execution_id')
    )
    
    # Match index
    op.create_table(
        'rule_match_index',
        sa.Column('customer_id', sa.Text(), nullable=False),
        sa.Column('tenant_id', sa.Text(), nullable=False),
        sa.Column('rule_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('rule_score', sa.Numeric(), nullable=True),
        sa.Column('is_current', sa.Boolean(), nullable=True),
        sa.Column('last_matched_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('customer_id', 'tenant_id', 'rule_id')
    )
    
    # Providers tables
    op.create_table(
        'providers',
        sa.Column('provider_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('base_url', sa.Text(), nullable=False),
        sa.Column('auth_type', sa.Text(), nullable=False),
        sa.Column('credentials', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('timeout_ms', sa.Integer(), nullable=False),
        sa.Column('retry_count', sa.Integer(), nullable=False),
        sa.Column('rate_limit_rps', sa.Integer(), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False),
        sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('provider_id'),
        sa.UniqueConstraint('name')
    )
    
    op.create_table(
        'provider_calls',
        sa.Column('call_id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('provider_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('correlation_id', sa.Text(), nullable=True),
        sa.Column('endpoint', sa.Text(), nullable=True),
        sa.Column('request_payload', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('response_status', sa.Integer(), nullable=True),
        sa.Column('response_body', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        sa.Column('cached', sa.Boolean(), nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['provider_id'], ['providers.provider_id'], ),
        sa.PrimaryKeyConstraint('call_id')
    )
    
    # Feature cache
    op.create_table(
        'feature_cache',
        sa.Column('cache_key', sa.Text(), nullable=False),
        sa.Column('features', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('expires_at', postgresql.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('cache_key')
    )
    
    op.create_index('feature_cache_exp_idx', 'feature_cache', ['expires_at'], unique=False)


def downgrade() -> None:
    op.drop_index('feature_cache_exp_idx', table_name='feature_cache')
    op.drop_table('feature_cache')
    op.drop_table('provider_calls')
    op.drop_table('providers')
    op.drop_table('rule_match_index')
    op.drop_table('rule_executions')
    op.drop_table('rule_schedules')
    op.drop_table('rule_versions')
    op.drop_table('rule_registry')

