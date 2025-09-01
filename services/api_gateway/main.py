# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Main FastAPI application for SRBM API Gateway.

Provides REST and WebSocket endpoints for data ingestion, risk assessment,
matchmaking, and real-time streaming within the GROWTH Digital Twin ecosystem.
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import structlog
import uvicorn

from .config import Settings, get_settings
from .auth import get_current_user, User
from .routes import (
    data_router,
    risk_router,
    matchmaking_router,
    explainability_router,
    admin_router,
)
from .websocket import websocket_router
from .events import EventManager

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer(),
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting SRBM API Gateway")
    
    # Initialize event manager
    app.state.event_manager = EventManager()
    await app.state.event_manager.start()
    
    logger.info("SRBM API Gateway started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down SRBM API Gateway")
    await app.state.event_manager.stop()
    logger.info("SRBM API Gateway shutdown complete")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    
    app = FastAPI(
        title="SRBM API Gateway",
        description="Smart Risk-Based Brokering Module API Gateway for GROWTH",
        version="1.0.0",
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        openapi_url="/openapi.json" if settings.debug else None,
        lifespan=lifespan,
    )
    
    # Add middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )
    
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.allowed_hosts,
    )
    
    # Add exception handlers
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request, exc):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.detail,
                "type": "http_error",
                "status_code": exc.status_code,
            },
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(request, exc):
        logger.error("Unhandled exception", exc_info=exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "Internal server error",
                "type": "internal_error",
                "status_code": 500,
            },
        )
    
    # Add routes
    app.include_router(
        data_router,
        prefix="/api/v1/data",
        tags=["data"],
        dependencies=[Depends(get_current_user)],
    )
    
    app.include_router(
        risk_router,
        prefix="/api/v1/risk",
        tags=["risk"],
        dependencies=[Depends(get_current_user)],
    )
    
    app.include_router(
        matchmaking_router,
        prefix="/api/v1/matchmaking",
        tags=["matchmaking"],
        dependencies=[Depends(get_current_user)],
    )
    
    app.include_router(
        explainability_router,
        prefix="/api/v1/explanations",
        tags=["explainability"],
        dependencies=[Depends(get_current_user)],
    )
    
    app.include_router(
        admin_router,
        prefix="/api/v1/admin",
        tags=["admin"],
        dependencies=[Depends(get_current_user)],
    )
    
    app.include_router(
        websocket_router,
        prefix="/ws",
        tags=["websocket"],
    )
    
    # Health check endpoint
    @app.get("/health", tags=["health"])
    async def health_check():
        """Health check endpoint."""
        return {
            "status": "healthy",
            "service": "srbm-api-gateway",
            "version": "1.0.0",
            "timestamp": structlog.processors.TimeStamper(fmt="iso")(),
        }
    
    # Root endpoint
    @app.get("/", tags=["root"])
    async def root():
        """Root endpoint with service information."""
        return {
            "service": "SRBM API Gateway",
            "description": "Smart Risk-Based Brokering Module for GROWTH",
            "version": "1.0.0",
            "docs": "/docs" if settings.debug else None,
            "health": "/health",
        }
    
    return app


app = create_app()


if __name__ == "__main__":
    settings = get_settings()
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info" if settings.debug else "warning",
    )
