"""
Tests for authentication and authorization.
"""
import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock, patch, MagicMock
from app.main import app


@pytest.mark.asyncio
async def test_missing_auth_header():
    """Test that requests without auth header are rejected."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/v1/me")
    
    assert response.status_code == 401
    data = response.json()
    assert data["status"] == "error"
    assert "authorization" in data["message"].lower()


@pytest.mark.asyncio
async def test_invalid_auth_header_format():
    """Test that malformed auth headers are rejected."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/v1/me",
            headers={"Authorization": "InvalidFormat token123"}
        )
    
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_endpoint_with_valid_token():
    """Test /me endpoint with mocked valid token."""
    # Mock token validation
    mock_claims = {
        "sub": "test-user-123",
        "email": "test@example.com",
        "preferred_username": "testuser",
        "name": "Test User",
        "realm_access": {
            "roles": ["analyst"]
        }
    }
    
    with patch("app.core.security.TokenValidator.validate_token", new_callable=AsyncMock) as mock_validate:
        mock_validate.return_value = mock_claims
        
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                "/v1/me",
                headers={"Authorization": "Bearer mock-token"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == "test-user-123"
        assert data["email"] == "test@example.com"
        assert "analyst" in data["roles"]


@pytest.mark.asyncio
async def test_decisions_endpoint_requires_auth():
    """Test that decisions endpoint requires authentication."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/v1/decisions",
            json={
                "transaction_id": "txn_123",
                "amount": 100.0,
                "currency": "USD"
            }
        )
    
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_decisions_endpoint_with_auth():
    """Test decisions endpoint with authentication."""
    mock_claims = {
        "sub": "test-user-123",
        "email": "test@example.com",
        "preferred_username": "testuser",
        "name": "Test User",
        "tenant_id": "tenant-001",
        "realm_access": {
            "roles": ["analyst"]
        }
    }
    
    mock_orchestrator_response = {
        "transaction_id": "txn_123",
        "decision": "approved",
        "risk_score": 0.23,
        "decision_id": "dec_abc123",
        "timestamp": "2025-10-25T10:30:00Z",
        "reasons": [],
        "metadata": {}
    }
    
    with patch("app.core.security.TokenValidator.validate_token", new_callable=AsyncMock) as mock_validate:
        mock_validate.return_value = mock_claims
        
        with patch("app.adapters.orchestrator_client.OrchestratorClient.post_decision", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_orchestrator_response
            
            async with AsyncClient(app=app, base_url="http://test") as client:
                response = await client.post(
                    "/v1/decisions",
                    headers={"Authorization": "Bearer mock-token"},
                    json={
                        "transaction_id": "txn_123",
                        "amount": 100.0,
                        "currency": "USD"
                    }
                )
            
            assert response.status_code == 200
            data = response.json()
            assert data["transaction_id"] == "txn_123"
            assert data["decision"] == "approved"
            assert "decision_id" in data
