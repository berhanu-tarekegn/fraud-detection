"""User management and RBAC models"""
import uuid
from datetime import datetime
from sqlalchemy import Column, Text, Boolean, Integer, TIMESTAMP, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.db.base import Base


class User(Base):
    """User accounts for fraud analysts and administrators"""
    __tablename__ = "users"

    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    username = Column(Text, unique=True, nullable=False, index=True)
    email = Column(Text, unique=True, nullable=False, index=True)
    full_name = Column(Text, nullable=False)
    
    password_hash = Column(Text, nullable=False)
    api_key = Column(Text, unique=True, nullable=True, index=True)
    
    role = Column(Text, nullable=False, default="analyst", index=True)
    team = Column(Text, nullable=True, index=True)
    permissions = Column(JSONB, nullable=True, default=list)
    
    is_active = Column(Boolean, default=True, index=True)
    is_locked = Column(Boolean, default=False)
    failed_login_attempts = Column(Integer, default=0)
    
    last_login_at = Column(TIMESTAMP, nullable=True)
    last_login_ip = Column(Text, nullable=True)
    
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        CheckConstraint(
            "role IN ('analyst', 'senior_analyst', 'manager', 'admin', 'viewer')",
            name="users_role_check"
        ),
    )


class UserActivity(Base):
    """User activity audit log"""
    __tablename__ = "user_activities"

    activity_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    
    activity_type = Column(Text, nullable=False, index=True)
    activity_description = Column(Text, nullable=False)
    activity_data = Column(JSONB, nullable=True, default=dict)
    
    performed_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, index=True)
