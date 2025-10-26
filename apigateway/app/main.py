"""
Main FastAPI application entry point.
Configures middleware, routers, and error handlers.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings
from app.core.logging_config import configure_logging, get_logger
from app.core.security import TokenValidator
from app.core.exceptions import GatewayException, gateway_exception_handler
from app.middleware.request_id import RequestIDMiddleware
from app.middleware.auth_middleware import AuthMiddleware
from app.middleware.tenant_middleware import TenantMiddleware
from app.routers.v1 import health, users, proxy, services, admin, auth, keycloak

logger = get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    logger.info("Starting API Gateway")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Keycloak URL: {settings.keycloak_url}")
    logger.info(f"Orchestrator URL: {settings.orchestrator_url}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down API Gateway")


# Configure logging
configure_logging(log_level=settings.log_level, log_format=settings.log_format)

# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Production-ready API Gateway for Fraud Detection System",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    swagger_ui_parameters={
        "persistAuthorization": True,  # Remember authorization between page refreshes
    },
)

# Add security scheme for Swagger UI
from fastapi.openapi.utils import get_openapi

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=settings.app_name,
        version=settings.app_version,
        description="Production-ready API Gateway for Fraud Detection System",
        routes=app.routes,
    )
    
    # Add JWT Bearer token security scheme
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Enter your JWT token from the /v1/auth/login endpoint",
        }
    }
    
    # Apply security globally (can be overridden per endpoint)
    openapi_schema["security"] = [{"BearerAuth": []}]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],#settings.cors_origins,
    allow_credentials=settings.cors_credentials,
    allow_methods=settings.cors_methods,
    allow_headers=settings.cors_headers,
)

# Add request ID middleware (first, so it's available to all other middleware)
app.add_middleware(RequestIDMiddleware)

# Initialize token validator
token_validator = TokenValidator(
    jwks_uri=settings.keycloak_jwks_uri,
    issuer=settings.keycloak_issuer,
    audience=settings.keycloak_client_id,
    cache_ttl=settings.jwks_cache_ttl,
)

# Add authentication middleware
app.add_middleware(AuthMiddleware, token_validator=token_validator)

# Add tenant middleware
app.add_middleware(TenantMiddleware)

# Register exception handlers
app.add_exception_handler(GatewayException, gateway_exception_handler)

# Include routers
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(admin.router)
app.include_router(keycloak.router)
app.include_router(services.router)
app.include_router(proxy.router)  # Proxy router should be last (catch-all)


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "docs": "/docs",
        "health": "/v1/health",
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
