"""remove username and password_hash columns

Revision ID: 007
Revises: 006
Create Date: 2025-10-26

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '007'
down_revision = '006'
branch_labels = None
depends_on = None


def upgrade():
    # Drop indexes and constraints first
    op.drop_index('ix_users_username', table_name='users')
    op.drop_constraint('users_username_key', 'users', type_='unique')
    
    # Drop the columns
    op.drop_column('users', 'username')
    op.drop_column('users', 'password_hash')


def downgrade():
    # Add the columns back
    op.add_column('users', sa.Column('username', sa.Text(), nullable=False))
    op.add_column('users', sa.Column('password_hash', sa.Text(), nullable=True))
    
    # Recreate indexes and constraints
    op.create_index('ix_users_username', 'users', ['username'])
    op.create_unique_constraint('users_username_key', 'users', ['username'])
