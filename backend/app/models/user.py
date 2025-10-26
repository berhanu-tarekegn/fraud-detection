"""User management and RBAC models"""
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, Boolean, Integer, TIMESTAMP, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.db.base import Base


class User(Base):
    """User accounts for fraud analysts and administrators"""
    __tablename__ = "users"

    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    keycloak_id = Column(String, unique=True, nullable=False, index=True)

    # Minimal cached data for display purposes
    email = Column(Text, unique=True, nullable=False, index=True)
    full_name = Column(Text, nullable=False)
    role = Column(String, nullable=False, default='analyst', index=True)
    is_active = Column(Boolean, default=True)

    # Backend-only
    api_key = Column(Text, unique=True, nullable=True)
    team = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        CheckConstraint(
            "role IN ('analyst', 'senior_analyst', 'manager', 'admin', 'super_admin', 'viewer')",
            name="users_role_check"
        ),
    )


class UserActivity(Base):
    """User activity audit log"""
    __tablename__ = "user_activities"

    activity_id = Column(UUID(as_uuid=True),
                         primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey(
        "users.user_id", ondelete="CASCADE"), nullable=False, index=True)

    activity_type = Column(Text, nullable=False, index=True)
    activity_description = Column(Text, nullable=False)
    activity_data = Column(JSONB, nullable=True, default=dict)

    performed_at = Column(TIMESTAMP, nullable=False,
                          default=datetime.utcnow, index=True)
