"""FastAPI application entry point"""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
import logging

from app.core.config import settings
from app.core.logging import setup_logging, RequestIDMiddleware
from app.core.errors import (
    FraudEngineError,
    RuleNotFoundError,
    RuleValidationError,
    ProviderError,
)
from app.routers import (
    admin,
    alerts,
    auth,
    cases,
    chatbot,
    dispositions,
    evaluate,
    investigation,
    keycloak,
    metrics,
    ml,
    providers,
    registration,
    rules,
    users,
    watchlists,
)
from app.routers import (
    rules,
    evaluate,
    providers,
    alerts,
    cases,
    dispositions,
    watchlists,
    users,
    investigation,
    metrics,
    ml,
    auth,
    keycloak,
    admin,
    registration,
)
from app.schemas.common import HealthResponse

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    description="Fraud Intelligence Engine MVP",
    version="0.1.0",
    docs_url=f"{settings.API_PREFIX}/docs",
    redoc_url=f"{settings.API_PREFIX}/redoc",
    openapi_url=f"{settings.API_PREFIX}/openapi.json"
)


# Custom OpenAPI schema to add JWT Bearer authentication
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=settings.APP_NAME,
        version="0.1.0",
        description="Fraud Intelligence Engine MVP - Real-time fraud detection with rule-based engine and JWT authentication",
        routes=app.routes,
    )
    
    # Add JWT Bearer security scheme
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "JWT Bearer Token Authentication. Login via API Gateway to get token."
        }
    }
    
    # Apply security globally to all endpoints except health
    for path, path_item in openapi_schema["paths"].items():
        if path != "/health":  # Don't require auth for health check
            for method, operation in path_item.items():
                if isinstance(operation, dict) and method in ["get", "post", "put", "delete", "patch"]:
                    operation["security"] = [{"BearerAuth": []}]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

# Add CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Add middleware
app.add_middleware(RequestIDMiddleware)


# Exception handlers
@app.exception_handler(FraudEngineError)
async def fraud_engine_error_handler(request: Request, exc: FraudEngineError):
    """Handle custom fraud engine errors"""
    logger.error(f"FraudEngineError: {exc}", extra={"error_type": type(exc).__name__})
    return JSONResponse(
        status_code=400,
        content={
            "detail": str(exc),
            "error_type": type(exc).__name__
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions"""
    logger.exception(f"Unexpected error: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "error_type": "InternalError"
        }
    )


# Health check
@app.get("/health", response_model=HealthResponse, tags=["health"])
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        app_name=settings.APP_NAME,
        version="0.1.0"
    )


# Include routers
app.include_router(rules.router, prefix=settings.API_PREFIX)
app.include_router(evaluate.router, prefix=settings.API_PREFIX)
app.include_router(providers.router, prefix=settings.API_PREFIX)
app.include_router(alerts.router, prefix=settings.API_PREFIX)
app.include_router(cases.router, prefix=settings.API_PREFIX)
app.include_router(dispositions.router, prefix=settings.API_PREFIX)
app.include_router(watchlists.router, prefix=settings.API_PREFIX)
app.include_router(users.router, prefix=settings.API_PREFIX)
app.include_router(investigation.router, prefix=settings.API_PREFIX)
app.include_router(metrics.router, prefix=settings.API_PREFIX)
app.include_router(ml.router, prefix=settings.API_PREFIX)
app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(keycloak.router, prefix=settings.API_PREFIX)
app.include_router(admin.router, prefix=settings.API_PREFIX)
app.include_router(registration.router, prefix=settings.API_PREFIX)
app.include_router(chatbot.router, prefix=settings.API_PREFIX)


# Startup event
@app.on_event("startup")
async def startup_event():
    """Application startup"""
    logger.info(
        "Application starting",
        extra={
            "app_name": settings.APP_NAME,
            "api_prefix": settings.API_PREFIX
        }
    )


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown"""
    logger.info("Application shutting down")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
