"""Add enterprise features

Revision ID: 002
Revises: 001
Create Date: 2025-10-20

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade():
    # Users table
    op.create_table(
        'users',
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('username', sa.Text(), nullable=False),
        sa.Column('email', sa.Text(), nullable=False),
        sa.Column('full_name', sa.Text(), nullable=False),
        sa.Column('password_hash', sa.Text(), nullable=False),
        sa.Column('api_key', sa.Text(), nullable=True),
        sa.Column('role', sa.Text(), nullable=False),
        sa.Column('team', sa.Text(), nullable=True),
        sa.Column('permissions', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('is_locked', sa.Boolean(), nullable=True),
        sa.Column('failed_login_attempts', sa.Integer(), nullable=True),
        sa.Column('last_login_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('last_login_ip', sa.Text(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(), nullable=False),
        sa.CheckConstraint("role IN ('analyst', 'senior_analyst', 'manager', 'admin', 'viewer')", name='users_role_check'),
        sa.PrimaryKeyConstraint('user_id'),
        sa.UniqueConstraint('username'),
        sa.UniqueConstraint('email'),
        sa.UniqueConstraint('api_key')
    )
    op.create_index('ix_users_username', 'users', ['username'])
    op.create_index('ix_users_email', 'users', ['email'])
    op.create_index('ix_users_role', 'users', ['role'])
    op.create_index('ix_users_is_active', 'users', ['is_active'])

    # User activities
    op.create_table(
        'user_activities',
        sa.Column('activity_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('activity_type', sa.Text(), nullable=False),
        sa.Column('activity_description', sa.Text(), nullable=False),
        sa.Column('activity_data', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('performed_at', sa.TIMESTAMP(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('activity_id')
    )
    op.create_index('ix_user_activities_user_id', 'user_activities', ['user_id'])
    op.create_index('ix_user_activities_performed_at', 'user_activities', ['performed_at'])

    # Alerts
    op.create_table(
        'alerts',
        sa.Column('alert_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('rule_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('rule_name', sa.Text(), nullable=False),
        sa.Column('rule_version', sa.Integer(), nullable=False),
        sa.Column('customer_id', sa.Text(), nullable=False),
        sa.Column('tenant_id', sa.Text(), nullable=True),
        sa.Column('score', sa.Integer(), nullable=False),
        sa.Column('decision', sa.Text(), nullable=False),
        sa.Column('reasons', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('evidence', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('status', sa.Text(), nullable=False),
        sa.Column('priority', sa.Text(), nullable=False),
        sa.Column('assigned_to', sa.Text(), nullable=True),
        sa.Column('assigned_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('alert_source', sa.Text(), nullable=True),
        sa.Column('is_duplicate', sa.Boolean(), nullable=True),
        sa.Column('duplicate_of', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('reviewed_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('closed_at', sa.TIMESTAMP(), nullable=True),
        sa.ForeignKeyConstraint(['rule_id'], ['rule_registry.rule_id']),
        sa.PrimaryKeyConstraint('alert_id')
    )
    op.create_index('ix_alerts_customer_id', 'alerts', ['customer_id'])
    op.create_index('ix_alerts_status', 'alerts', ['status'])
    op.create_index('ix_alerts_assigned_to', 'alerts', ['assigned_to'])
    op.create_index('ix_alerts_created_at', 'alerts', ['created_at'])

    # Alert notes
    op.create_table(
        'alert_notes',
        sa.Column('note_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('alert_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('note_text', sa.Text(), nullable=False),
        sa.Column('note_type', sa.Text(), nullable=True),
        sa.Column('created_by', sa.Text(), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.ForeignKeyConstraint(['alert_id'], ['alerts.alert_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('note_id')
    )

    # Alert tags
    op.create_table(
        'alert_tags',
        sa.Column('tag_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('alert_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tag_name', sa.Text(), nullable=False),
        sa.Column('tag_value', sa.Text(), nullable=True),
        sa.Column('created_by', sa.Text(), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.ForeignKeyConstraint(['alert_id'], ['alerts.alert_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('tag_id')
    )

    # Cases
    op.create_table(
        'cases',
        sa.Column('case_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('alert_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('case_number', sa.Text(), nullable=False),
        sa.Column('case_type', sa.Text(), nullable=False),
        sa.Column('customer_id', sa.Text(), nullable=False),
        sa.Column('status', sa.Text(), nullable=False),
        sa.Column('priority', sa.Text(), nullable=False),
        sa.Column('assigned_to', sa.Text(), nullable=True),
        sa.Column('fraud_amount', sa.Numeric(15, 2), nullable=True),
        sa.Column('disposition', sa.Text(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('resolved_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('created_by', sa.Text(), nullable=False),
        sa.CheckConstraint("status IN ('open', 'investigating', 'resolved', 'closed')", name='cases_status_check'),
        sa.ForeignKeyConstraint(['alert_id'], ['alerts.alert_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('case_id'),
        sa.UniqueConstraint('case_number')
    )
    op.create_index('ix_cases_alert_id', 'cases', ['alert_id'])
    op.create_index('ix_cases_status', 'cases', ['status'])
    op.create_index('ix_cases_customer_id', 'cases', ['customer_id'])
    op.create_index('ix_cases_created_at', 'cases', ['created_at'])
    op.create_index('ix_cases_assigned_to', 'cases', ['assigned_to'])

    # Case notes
    op.create_table(
        'case_notes',
        sa.Column('note_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('case_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('note_text', sa.Text(), nullable=False),
        sa.Column('created_by', sa.Text(), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.ForeignKeyConstraint(['case_id'], ['cases.case_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('note_id')
    )
    op.create_index('ix_case_notes_case_id', 'case_notes', ['case_id'])

    # Case activities
    op.create_table(
        'case_activities',
        sa.Column('activity_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('case_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('activity_type', sa.Text(), nullable=False),
        sa.Column('activity_description', sa.Text(), nullable=False),
        sa.Column('performed_by', sa.Text(), nullable=False),
        sa.Column('performed_at', sa.TIMESTAMP(), nullable=False),
        sa.ForeignKeyConstraint(['case_id'], ['cases.case_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('activity_id')
    )
    op.create_index('ix_case_activities_case_id', 'case_activities', ['case_id'])
    op.create_index('ix_case_activities_performed_at', 'case_activities', ['performed_at'])

    # Case attachments
    op.create_table(
        'case_attachments',
        sa.Column('attachment_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('case_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('file_name', sa.Text(), nullable=False),
        sa.Column('file_type', sa.Text(), nullable=False),
        sa.Column('file_size', sa.Integer(), nullable=False),
        sa.Column('file_path', sa.Text(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('uploaded_by', sa.Text(), nullable=False),
        sa.Column('uploaded_at', sa.TIMESTAMP(), nullable=False),
        sa.ForeignKeyConstraint(['case_id'], ['cases.case_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('attachment_id')
    )
    op.create_index('ix_case_attachments_case_id', 'case_attachments', ['case_id'])

    # Dispositions
    op.create_table(
        'dispositions',
        sa.Column('disposition_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('case_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('disposition_type', sa.Text(), nullable=False),
        sa.Column('disposition_reason', sa.Text(), nullable=False),
        sa.Column('fraud_amount', sa.Numeric(15, 2), nullable=True),
        sa.Column('resolved_by', sa.Text(), nullable=False),
        sa.Column('resolved_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.CheckConstraint("disposition_type IN ('true_positive', 'false_positive', 'unable_to_determine')", name='dispositions_type_check'),
        sa.ForeignKeyConstraint(['case_id'], ['cases.case_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('disposition_id'),
        sa.UniqueConstraint('case_id')
    )

    # Disposition metrics
    op.create_table(
        'disposition_metrics',
        sa.Column('metric_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('date', sa.TIMESTAMP(), nullable=False),
        sa.Column('period_type', sa.Text(), nullable=False),
        sa.Column('rule_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('total_dispositions', sa.Integer(), nullable=True),
        sa.Column('true_positives', sa.Integer(), nullable=True),
        sa.Column('false_positives', sa.Integer(), nullable=True),
        sa.Column('precision_rate', sa.Numeric(5, 4), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.PrimaryKeyConstraint('metric_id')
    )

    # Watchlists
    op.create_table(
        'watchlists',
        sa.Column('watchlist_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('entity_type', sa.Text(), nullable=False),
        sa.Column('entity_value', sa.Text(), nullable=False),
        sa.Column('list_type', sa.Text(), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('created_by', sa.Text(), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.CheckConstraint("list_type IN ('blocklist', 'greylist', 'whitelist')", name='watchlists_type_check'),
        sa.PrimaryKeyConstraint('watchlist_id')
    )
    op.create_index('ix_watchlists_entity', 'watchlists', ['entity_type', 'entity_value'])

    # Watchlist matches
    op.create_table(
        'watchlist_matches',
        sa.Column('match_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('watchlist_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('customer_id', sa.Text(), nullable=True),
        sa.Column('matched_at', sa.TIMESTAMP(), nullable=False),
        sa.ForeignKeyConstraint(['watchlist_id'], ['watchlists.watchlist_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('match_id')
    )


def downgrade():
    op.drop_table('watchlist_matches')
    op.drop_table('watchlists')
    op.drop_table('disposition_metrics')
    op.drop_table('dispositions')
    op.drop_table('case_attachments')
    op.drop_table('case_activities')
    op.drop_table('case_notes')
    op.drop_table('cases')
    op.drop_table('alert_tags')
    op.drop_table('alert_notes')
    op.drop_table('alerts')
    op.drop_table('user_activities')
    op.drop_table('users')
