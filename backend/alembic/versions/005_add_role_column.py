"""Add role column to users table

Revision ID: 005
Revises: 004
Create Date: 2025-10-26

"""
from alembic import op
import sqlalchemy as sa

revision = '005'
down_revision = '004'
branch_labels = None
depends_on = None


def upgrade():
    """Add role column to users table"""
    # # Add role column with default value 'analyst'
    # op.add_column('users', sa.Column('role', sa.String(), nullable=False, server_default='analyst'))

    # # Create index on role for faster queries
    # op.create_index('ix_users_role', 'users', ['role'], unique=False)
    pass


def downgrade():
    """Remove role column"""
    op.drop_index('ix_users_role', table_name='users')
    op.drop_column('users', 'role')
