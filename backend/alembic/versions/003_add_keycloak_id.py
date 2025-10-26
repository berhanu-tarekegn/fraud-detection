"""Add keycloak_id to users table

Revision ID: 003
Revises: 002
Create Date: 2025-10-25

"""
from alembic import op
import sqlalchemy as sa

revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None


def upgrade():
    """Add keycloak_id column to users table for Keycloak integration"""
    # Add keycloak_id column
    op.add_column('users', sa.Column('keycloak_id', sa.String(), nullable=True))
    
    # Create unique index on keycloak_id
    op.create_index('ix_users_keycloak_id', 'users', ['keycloak_id'], unique=True)
    
    # Make password_hash nullable (since Keycloak manages passwords)
    op.alter_column('users', 'password_hash',
                    existing_type=sa.Text(),
                    nullable=True)


def downgrade():
    """Remove keycloak_id column"""
    op.drop_index('ix_users_keycloak_id', table_name='users')
    op.drop_column('users', 'keycloak_id')
    
    # Revert password_hash to non-nullable
    op.alter_column('users', 'password_hash',
                    existing_type=sa.Text(),
                    nullable=False)
