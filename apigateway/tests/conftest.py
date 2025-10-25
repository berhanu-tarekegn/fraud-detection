"""Test configuration and fixtures."""
import pytest


@pytest.fixture
def mock_token():
    """Fixture for mock JWT token."""
    return "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.mock.token"


@pytest.fixture
def mock_user_claims():
    """Fixture for mock user claims."""
    return {
        "sub": "test-user-123",
        "email": "test@example.com",
        "preferred_username": "testuser",
        "name": "Test User",
        "tenant_id": "tenant-001",
        "realm_access": {
            "roles": ["analyst"]
        }
    }
