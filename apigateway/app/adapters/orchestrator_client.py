"""
Orchestrator client adapter.
Handles communication with the fraud intelligence orchestrator service.
"""
import httpx
from typing import Any, Dict, Optional
from loguru import logger
import asyncio

from app.config import settings
from app.core.exceptions import OrchestratorError


class OrchestratorClient:
    """HTTP client for orchestrator service with retry logic."""
    
    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: Optional[int] = None,
        max_retries: Optional[int] = None,
        retry_delay: Optional[float] = None,
    ):
        """
        Initialize orchestrator client.
        
        Args:
            base_url: Orchestrator base URL (defaults to settings)
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
            retry_delay: Delay between retries in seconds
        """
        self.base_url = (base_url or settings.orchestrator_url).rstrip("/")
        self.timeout = timeout or settings.orchestrator_timeout
        self.max_retries = max_retries or settings.orchestrator_max_retries
        self.retry_delay = retry_delay or settings.orchestrator_retry_delay
    
    async def _make_request_with_retry(
        self,
        method: str,
        endpoint: str,
        **kwargs
    ) -> httpx.Response:
        """
        Make HTTP request with retry logic.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            **kwargs: Additional request parameters
            
        Returns:
            HTTP response
            
        Raises:
            OrchestratorError: If all retries fail
        """
        url = f"{self.base_url}{endpoint}"
        last_exception = None
        
        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.request(method, url, **kwargs)
                    response.raise_for_status()
                    return response
                    
            except httpx.HTTPStatusError as e:
                logger.warning(
                    f"Orchestrator HTTP error (attempt {attempt + 1}/{self.max_retries})",
                    extra={
                        "status_code": e.response.status_code,
                        "url": url,
                        "method": method,
                    }
                )
                last_exception = e
                
                # Don't retry client errors (4xx)
                if 400 <= e.response.status_code < 500:
                    raise OrchestratorError(
                        message="Orchestrator request failed",
                        detail=f"Status {e.response.status_code}: {e.response.text}"
                    )
                
            except (httpx.TimeoutException, httpx.ConnectError, httpx.RequestError) as e:
                logger.warning(
                    f"Orchestrator connection error (attempt {attempt + 1}/{self.max_retries})",
                    extra={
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
        error_msg = f"Orchestrator unavailable after {self.max_retries} attempts"
        logger.error(error_msg, extra={"last_error": str(last_exception)})
        raise OrchestratorError(
            message=error_msg,
            detail=str(last_exception)
        )
    
    async def post_decision(
        self,
        payload: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Send decision request to orchestrator.
        
        Args:
            payload: Decision request payload
            headers: Optional HTTP headers
            
        Returns:
            Decision response from orchestrator
            
        Raises:
            OrchestratorError: If request fails
        """
        try:
            response = await self._make_request_with_retry(
                method="POST",
                endpoint="/api/decisions",
                json=payload,
                headers=headers or {},
            )
            
            return response.json()
            
        except OrchestratorError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error calling orchestrator: {str(e)}")
            raise OrchestratorError(
                message="Failed to process decision request",
                detail=str(e)
            )
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Check orchestrator health.
        
        Returns:
            Health status response
        """
        try:
            response = await self._make_request_with_retry(
                method="GET",
                endpoint="/health",
            )
            return response.json()
        except Exception as e:
            logger.warning(f"Orchestrator health check failed: {str(e)}")
            return {"status": "unhealthy", "error": str(e)}
