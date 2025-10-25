"""
Custom exception classes and error handling utilities.
Provides structured error responses for the API Gateway.
"""
from typing import Any, Optional, Dict
from fastapi import HTTPException, status
from fastapi.responses import JSONResponse


class GatewayException(Exception):
    """Base exception for API Gateway errors."""
    
    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail: Optional[str] = None
    ):
        self.message = message
        self.status_code = status_code
        self.detail = detail
        super().__init__(self.message)


class AuthenticationError(GatewayException):
    """Authentication-related errors."""
    
    def __init__(self, message: str, detail: Optional[str] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail
        )


class AuthorizationError(GatewayException):
    """Authorization-related errors."""
    
    def __init__(self, message: str, detail: Optional[str] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail
        )


class OrchestratorError(GatewayException):
    """Orchestrator service errors."""
    
    def __init__(self, message: str, detail: Optional[str] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=detail
        )


class ValidationError(GatewayException):
    """Request validation errors."""
    
    def __init__(self, message: str, detail: Optional[str] = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail
        )


def create_error_response(
    status_code: int,
    message: str,
    detail: Optional[str] = None,
    request_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Create standardized error response.
    
    Args:
        status_code: HTTP status code
        message: Error message
        detail: Additional error details
        request_id: Request correlation ID
        
    Returns:
        Standardized error dictionary
    """
    error_response = {
        "status": "error",
        "message": message,
    }
    
    if detail:
        error_response["detail"] = detail
    
    if request_id:
        error_response["request_id"] = request_id
    
    return error_response


async def gateway_exception_handler(request, exc: GatewayException) -> JSONResponse:
    """
    Global exception handler for GatewayException.
    
    Args:
        request: FastAPI request object
        exc: GatewayException instance
        
    Returns:
        JSONResponse with error details
    """
    request_id = getattr(request.state, "request_id", None)
    
    return JSONResponse(
        status_code=exc.status_code,
        content=create_error_response(
            status_code=exc.status_code,
            message=exc.message,
            detail=exc.detail,
            request_id=request_id
        )
    )
