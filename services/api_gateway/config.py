# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Configuration management for SRBM API Gateway.

Handles environment-based configuration with validation and defaults
for the API Gateway service.
"""

import os
from functools import lru_cache
from typing import List, Optional

from pydantic import BaseSettings, Field, validator


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    # Server configuration
    host: str = Field(default="0.0.0.0", env="SRBM_HOST")
    port: int = Field(default=8000, env="SRBM_PORT")
    debug: bool = Field(default=False, env="SRBM_DEBUG")
    
    # Security
    secret_key: str = Field(env="SRBM_SECRET_KEY")
    algorithm: str = Field(default="HS256", env="SRBM_ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, env="SRBM_ACCESS_TOKEN_EXPIRE_MINUTES")
    
    # CORS
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8080"],
        env="SRBM_CORS_ORIGINS",
    )
    allowed_hosts: List[str] = Field(
        default=["*"],
        env="SRBM_ALLOWED_HOSTS",
    )
    
    # Database
    database_url: str = Field(env="SRBM_DATABASE_URL")
    redis_url: str = Field(default="redis://localhost:6379", env="SRBM_REDIS_URL")
    
    # Messaging
    kafka_bootstrap_servers: List[str] = Field(
        default=["localhost:9092"],
        env="SRBM_KAFKA_BOOTSTRAP_SERVERS",
    )
    nats_url: str = Field(default="nats://localhost:4222", env="SRBM_NATS_URL")
    
    # External services
    ingestion_service_url: str = Field(
        default="http://localhost:8001",
        env="SRBM_INGESTION_SERVICE_URL",
    )
    enrichment_service_url: str = Field(
        default="http://localhost:8002",
        env="SRBM_ENRICHMENT_SERVICE_URL",
    )
    risk_scoring_service_url: str = Field(
        default="http://localhost:8003",
        env="SRBM_RISK_SCORING_SERVICE_URL",
    )
    matchmaking_service_url: str = Field(
        default="http://localhost:8004",
        env="SRBM_MATCHMAKING_SERVICE_URL",
    )
    explainability_service_url: str = Field(
        default="http://localhost:8005",
        env="SRBM_EXPLAINABILITY_SERVICE_URL",
    )
    
    # LLM Configuration
    llm_provider: str = Field(default="local", env="SRBM_LLM_PROVIDER")
    llm_model: str = Field(default="llama-2-7b", env="SRBM_LLM_MODEL")
    llm_api_key: Optional[str] = Field(default=None, env="SRBM_LLM_API_KEY")
    llm_base_url: Optional[str] = Field(default=None, env="SRBM_LLM_BASE_URL")
    
    # Monitoring
    prometheus_enabled: bool = Field(default=True, env="SRBM_PROMETHEUS_ENABLED")
    metrics_port: int = Field(default=9090, env="SRBM_METRICS_PORT")
    
    # Logging
    log_level: str = Field(default="INFO", env="SRBM_LOG_LEVEL")
    log_format: str = Field(default="json", env="SRBM_LOG_FORMAT")
    
    # Rate limiting
    rate_limit_enabled: bool = Field(default=True, env="SRBM_RATE_LIMIT_ENABLED")
    rate_limit_requests: int = Field(default=100, env="SRBM_RATE_LIMIT_REQUESTS")
    rate_limit_window: int = Field(default=60, env="SRBM_RATE_LIMIT_WINDOW")
    
    # Cache
    cache_enabled: bool = Field(default=True, env="SRBM_CACHE_ENABLED")
    cache_ttl: int = Field(default=300, env="SRBM_CACHE_TTL")
    
    # Feature flags
    feature_websocket_enabled: bool = Field(default=True, env="SRBM_FEATURE_WEBSOCKET_ENABLED")
    feature_streaming_enabled: bool = Field(default=True, env="SRBM_FEATURE_STREAMING_ENABLED")
    feature_explainability_enabled: bool = Field(default=True, env="SRBM_FEATURE_EXPLAINABILITY_ENABLED")
    
    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
    
    @validator("cors_origins", pre=True)
    def parse_cors_origins(cls, v):
        """Parse CORS origins from string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    @validator("allowed_hosts", pre=True)
    def parse_allowed_hosts(cls, v):
        """Parse allowed hosts from string or list."""
        if isinstance(v, str):
            return [host.strip() for host in v.split(",")]
        return v
    
    @validator("kafka_bootstrap_servers", pre=True)
    def parse_kafka_servers(cls, v):
        """Parse Kafka bootstrap servers from string or list."""
        if isinstance(v, str):
            return [server.strip() for server in v.split(",")]
        return v
    
    @validator("secret_key")
    def validate_secret_key(cls, v):
        """Validate secret key is set and secure."""
        if not v:
            raise ValueError("SECRET_KEY must be set")
        if len(v) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters long")
        return v
    
    @validator("database_url")
    def validate_database_url(cls, v):
        """Validate database URL format."""
        if not v:
            raise ValueError("DATABASE_URL must be set")
        if not v.startswith(("postgresql://", "postgres://")):
            raise ValueError("DATABASE_URL must be a PostgreSQL URL")
        return v
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return not self.debug
    
    @property
    def service_urls(self) -> dict:
        """Get all service URLs."""
        return {
            "ingestion": self.ingestion_service_url,
            "enrichment": self.enrichment_service_url,
            "risk_scoring": self.risk_scoring_service_url,
            "matchmaking": self.matchmaking_service_url,
            "explainability": self.explainability_service_url,
        }


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Environment-specific configurations
class DevelopmentSettings(Settings):
    """Development environment settings."""
    
    debug: bool = True
    log_level: str = "DEBUG"
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:8080", "http://127.0.0.1:3000"]
    allowed_hosts: List[str] = ["localhost", "127.0.0.1", "*"]


class ProductionSettings(Settings):
    """Production environment settings."""
    
    debug: bool = False
    log_level: str = "WARNING"
    cors_origins: List[str] = []  # Set specific origins in production
    allowed_hosts: List[str] = []  # Set specific hosts in production
    rate_limit_enabled: bool = True
    cache_enabled: bool = True


class TestSettings(Settings):
    """Test environment settings."""
    
    debug: bool = True
    log_level: str = "DEBUG"
    database_url: str = "postgresql://test:test@localhost:5432/srbm_test"
    redis_url: str = "redis://localhost:6379/1"
    secret_key: str = "test-secret-key-for-testing-only-32-chars"
    cors_origins: List[str] = ["http://localhost:3000"]
    allowed_hosts: List[str] = ["localhost", "127.0.0.1"]


def get_environment_settings() -> Settings:
    """Get settings based on environment."""
    environment = os.getenv("SRBM_ENVIRONMENT", "development").lower()
    
    if environment == "production":
        return ProductionSettings()
    elif environment == "test":
        return TestSettings()
    else:
        return DevelopmentSettings()
