"""
Generic HTTP client for routing to downstream services.
"""
import httpx
from typing import Any, Dict, Optional
from loguru import logger
import asyncio

from app.core.service_registry import ServiceEndpoint
from app.core.exceptions import GatewayException


class ServiceClient:
    """Generic HTTP client for downstream services with retry logic."""
    
    def __init__(self, service: ServiceEndpoint):
        """
        Initialize service client.
        
        Args:
            service: Service endpoint configuration
        """
        self.service = service
        self.base_url = service.base_url.rstrip("/")
        self.timeout = service.timeout
        self.max_retries = service.max_retries
        self.retry_delay = service.retry_delay
    
    async def _make_request_with_retry(
        self,
        method: str,
        path: str,
        **kwargs
    ) -> httpx.Response:
        """
        Make HTTP request with retry logic.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            path: Request path (will be appended to base_url)
            **kwargs: Additional request parameters (headers, json, params, etc.)
            
        Returns:
            HTTP response
            
        Raises:
            GatewayException: If all retries fail
        """
        # Ensure path starts with /
        if not path.startswith("/"):
            path = f"/{path}"
        
        url = f"{self.base_url}{path}"
        last_exception = None
        
        # Log request details
        logger.info(
            f"Making request to {self.service.name}",
            extra={
                "service": self.service.name,
                "method": method,
                "url": url,
                "headers": kwargs.get("headers", {}),
                "has_json": "json" in kwargs,
                "has_data": "data" in kwargs,
            }
        )
        
        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.request(method, url, **kwargs)
                    response.raise_for_status()
                    return response
                    
            except httpx.HTTPStatusError as e:
                response_text = e.response.text if e.response.text else "(empty)"
                status_code = e.response.status_code
                attempt_num = attempt + 1
                
                logger.warning(
                    "Service HTTP error",
                    extra={
                        "service": self.service.name,
                        "status_code": status_code,
                        "attempt": f"{attempt_num}/{self.max_retries}",
                        "url": url,
                        "method": method,
                        "response_text": response_text[:500],
                    }
                )
                last_exception = e
                
                # Don't retry client errors (4xx)
                if 400 <= status_code < 500:
                    raise GatewayException(
                        message=f"{self.service.name} service request failed",
                        detail=f"Status {status_code}: {response_text}",
                        status_code=status_code,
                    )
                
            except (httpx.TimeoutException, httpx.ConnectError, httpx.RequestError) as e:
                logger.warning(
                    f"Service connection error (attempt {attempt + 1}/{self.max_retries})",
                    extra={
                        "service": self.service.name,
                        "error": str(e),
                        "url": url,
                        "method": method,
                    }
                )
                last_exception = e
            
            # Wait before retry (exponential backoff)
            if attempt < self.max_retries - 1:
                delay = self.retry_delay * (2 ** attempt)
                await asyncio.sleep(delay)
        
        # All retries failed
        error_msg = f"{self.service.name} service unavailable after {self.max_retries} attempts"
        logger.error(error_msg, extra={"last_error": str(last_exception)})
        raise GatewayException(
            message=error_msg,
            detail=str(last_exception),
            status_code=502,
        )
    
    async def forward_request(
        self,
        method: str,
        path: str,
        headers: Optional[Dict[str, str]] = None,
        json: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """
        Forward request to service and return JSON response.
        
        Args:
            method: HTTP method
            path: Request path
            headers: Optional headers
            json: Optional JSON body
            params: Optional query parameters
            data: Optional form data
            
        Returns:
            JSON response from service
        """
        try:
            response = await self._make_request_with_retry(
                method=method,
                path=path,
                headers=headers or {},
                json=json,
                params=params,
                data=data,
            )
            
            try:
                return response.json()
            except Exception as json_error:
                logger.error(
                    "Failed to parse JSON response",
                    extra={
                        "service": self.service.name,
                        "error": str(json_error),
                        "response_text": response.text[:500],
                        "status_code": response.status_code,
                    }
                )
                raise GatewayException(
                    message=f"Invalid response from {self.service.name}",
                    detail="Failed to parse JSON response",
                    status_code=502,
                )
            
        except GatewayException:
            raise
        except Exception as e:
            logger.error(
                "Unexpected error",
                extra={
                    "service": self.service.name,
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
            raise GatewayException(
                message=f"Failed to communicate with {self.service.name}",
                detail=str(e),
                status_code=500,
            )
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Check service health.
        
        Returns:
            Health status response
        """
        try:
            if self.service.health_endpoint:
                response = await self._make_request_with_retry(
                    method="GET",
                    path=self.service.health_endpoint,
                )
                return response.json()
            else:
                return {"status": "unknown", "message": "No health endpoint configured"}
        except Exception as e:
            logger.warning(f"{self.service.name} health check failed: {str(e)}")
            return {"status": "unhealthy", "error": str(e)}
