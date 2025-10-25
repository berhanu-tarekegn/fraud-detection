"""
Service registry configuration.
Maps service names to their endpoints and configurations.
"""
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from app.config import settings


class ServiceEndpoint(BaseModel):
    """Service endpoint configuration."""
    
    name: str = Field(..., description="Service name")
    base_url: str = Field(..., description="Service base URL")
    timeout: int = Field(default=30, description="Request timeout in seconds")
    max_retries: int = Field(default=3, description="Maximum retry attempts")
    retry_delay: float = Field(default=1.0, description="Initial retry delay")
    health_endpoint: Optional[str] = Field(default="/health", description="Health check endpoint")
    required_roles: Optional[List[str]] = Field(default=None, description="Required roles to access this service")


class ServiceRegistry:
    """
    Service registry for managing downstream service endpoints.
    Supports dynamic service discovery and routing.
    """
    
    def __init__(self):
        """Initialize service registry with configured services."""
        self._services: Dict[str, ServiceEndpoint] = {}
        self._load_services()
    
    def _load_services(self) -> None:
        """Load services from configuration."""
        # Load from environment variables
        # Service format: SERVICE_<NAME>_URL, SERVICE_<NAME>_TIMEOUT, etc.
        
        # Default orchestrator service
        if settings.orchestrator_url:
            self.register_service(ServiceEndpoint(
                name="orchestrator",
                base_url=settings.orchestrator_url,
                timeout=settings.orchestrator_timeout,
                max_retries=settings.orchestrator_max_retries,
                retry_delay=settings.orchestrator_retry_delay,
                health_endpoint="/health",
                required_roles=None,  # No role restriction
            ))
        
        # Additional services can be loaded from environment
        # Example: SERVICE_ANALYTICS_URL=http://analytics:8002
        import os
        for key, value in os.environ.items():
            if key.startswith("SERVICE_") and key.endswith("_URL"):
                service_name = key.replace("SERVICE_", "").replace("_URL", "").lower()
                if service_name != "orchestrator":  # Already registered
                    timeout_key = f"SERVICE_{service_name.upper()}_TIMEOUT"
                    retries_key = f"SERVICE_{service_name.upper()}_MAX_RETRIES"
                    
                    self.register_service(ServiceEndpoint(
                        name=service_name,
                        base_url=value,
                        timeout=int(os.getenv(timeout_key, "30")),
                        max_retries=int(os.getenv(retries_key, "3")),
                        retry_delay=1.0,
                    ))
    
    def register_service(self, service: ServiceEndpoint) -> None:
        """
        Register a new service.
        
        Args:
            service: Service endpoint configuration
        """
        self._services[service.name] = service
    
    def get_service(self, name: str) -> Optional[ServiceEndpoint]:
        """
        Get service by name.
        
        Args:
            name: Service name
            
        Returns:
            Service endpoint or None if not found
        """
        return self._services.get(name)
    
    def list_services(self) -> List[ServiceEndpoint]:
        """
        List all registered services.
        
        Returns:
            List of service endpoints
        """
        return list(self._services.values())
    
    def remove_service(self, name: str) -> bool:
        """
        Remove a service from registry.
        
        Args:
            name: Service name
            
        Returns:
            True if removed, False if not found
        """
        if name in self._services:
            del self._services[name]
            return True
        return False
    
    def check_service_access(self, service_name: str, user_roles: List[str]) -> bool:
        """
        Check if user has access to a service based on roles.
        
        Args:
            service_name: Name of the service
            user_roles: User's roles from JWT
            
        Returns:
            True if user has access, False otherwise
        """
        service = self.get_service(service_name)
        if not service:
            return False
        
        # If no roles required, allow access
        if not service.required_roles:
            return True
        
        # Check if user has any of the required roles
        return any(role in user_roles for role in service.required_roles)


# Global service registry instance
service_registry = ServiceRegistry()
