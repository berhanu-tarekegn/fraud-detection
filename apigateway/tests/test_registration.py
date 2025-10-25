"""
Tests for user registration endpoint.
"""
import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock, patch
from app.main import app


@pytest.mark.asyncio
async def test_registration_endpoint_exists():
    """Test that registration endpoint is accessible."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Should fail with validation error, not 404
        response = await client.post("/v1/register", json={})
    
    assert response.status_code != 404


@pytest.mark.asyncio
async def test_registration_with_valid_data():
    """Test registration with valid data and passing fraud check."""
    
    # Mock orchestrator response (low risk - approved)
    mock_fraud_response = {
        "transaction_id": "reg_abc123",
        "decision": "approved",
        "risk_score": 0.15,
        "decision_id": "dec_xyz789",
        "timestamp": "2025-10-25T10:30:00Z",
        "reasons": [],
        "metadata": {}
    }
    
    # Mock Keycloak user creation
    mock_keycloak_response = {
        "user_id": "test-user-id-123",
        "username": "testuser",
        "email": "test@example.com",
        "tenant_id": "tenant-001",
        "roles": ["analyst"]
    }
    
    with patch("app.adapters.orchestrator_client.OrchestratorClient.post_decision", new_callable=AsyncMock) as mock_fraud:
        mock_fraud.return_value = mock_fraud_response
        
        with patch("app.adapters.keycloak_client.KeycloakClient.create_user", new_callable=AsyncMock) as mock_keycloak:
            mock_keycloak.return_value = mock_keycloak_response
            
            async with AsyncClient(app=app, base_url="http://test") as client:
                response = await client.post(
                    "/v1/register",
                    json={
                        "username": "testuser",
                        "email": "test@example.com",
                        "password": "SecurePass123!",
                        "first_name": "Test",
                        "last_name": "User",
                        "phone_number": "+1234567890"
                    }
                )
            
            assert response.status_code == 201
            data = response.json()
            assert data["status"] == "success"
            assert data["username"] == "testuser"
            assert data["email"] == "test@example.com"
            assert "user_id" in data
            assert data["fraud_risk_score"] < 0.7


@pytest.mark.asyncio
async def test_registration_rejected_high_fraud_risk():
    """Test registration rejection due to high fraud risk."""
    
    # Mock orchestrator response (high risk - declined)
    mock_fraud_response = {
        "transaction_id": "reg_abc123",
        "decision": "declined",
        "risk_score": 0.95,
        "decision_id": "dec_xyz789",
        "timestamp": "2025-10-25T10:30:00Z",
        "reasons": ["High fraud risk score", "Suspicious patterns"],
        "metadata": {}
    }
    
    with patch("app.adapters.orchestrator_client.OrchestratorClient.post_decision", new_callable=AsyncMock) as mock_fraud:
        mock_fraud.return_value = mock_fraud_response
        
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                "/v1/register",
                json={
                    "username": "baduser",
                    "email": "bad@example.com",
                    "password": "SecurePass123!",
                    "first_name": "Bad",
                    "last_name": "User",
                }
            )
        
        assert response.status_code == 201  # Still returns 201, but with rejection status
        data = response.json()
        assert data["status"] == "rejected"
        assert "user_id" not in data or data["user_id"] is None
        assert data["fraud_risk_score"] > 0.7
        assert "rejection_reasons" in data


@pytest.mark.asyncio
async def test_registration_validation_errors():
    """Test registration with invalid data."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Missing required fields
        response = await client.post(
            "/v1/register",
            json={
                "username": "test"
            }
        )
    
    assert response.status_code == 422  # Validation error
