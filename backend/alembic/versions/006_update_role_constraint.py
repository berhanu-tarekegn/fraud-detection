"""update role constraint to include super_admin

Revision ID: 006
Revises: 005
Create Date: 2025-10-26

"""
from alembic import op

# revision identifiers, used by Alembic.
revision = '006'
down_revision = '005'
branch_labels = None
depends_on = None


def upgrade():
    # Drop the old constraint
    op.drop_constraint('users_role_check', 'users', type_='check')
    
    # Add the new constraint with super_admin included
    op.create_check_constraint(
        'users_role_check',
        'users',
        "role IN ('analyst', 'senior_analyst', 'manager', 'admin', 'super_admin', 'viewer')"
    )


def downgrade():
    # Drop the new constraint
    op.drop_constraint('users_role_check', 'users', type_='check')
    
    # Restore the old constraint
    op.create_check_constraint(
        'users_role_check',
        'users',
        "role IN ('analyst', 'senior_analyst', 'manager', 'admin', 'viewer')"
    )
