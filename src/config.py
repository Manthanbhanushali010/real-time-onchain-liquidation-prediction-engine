"""
Configuration management for LiquidWatch Pro
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # Application
    app_name: str = "LiquidWatch Pro"
    app_version: str = "1.0.0"
    debug: bool = Field(default=False, env="DEBUG")
    
    # API
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    api_workers: int = Field(default=4, env="API_WORKERS")
    
    # Blockchain
    ethereum_rpc_url: str = Field(env="ETHEREUM_RPC_URL")
    ethereum_http_url: str = Field(env="ETHEREUM_HTTP_URL")
    ethereum_ws_url: Optional[str] = Field(default=None, env="ETHEREUM_WS_URL")
    
    # Kafka
    kafka_bootstrap_servers: str = Field(default="localhost:9092", env="KAFKA_BOOTSTRAP_SERVERS")
    kafka_client_id: str = Field(default="liquidwatch", env="KAFKA_CLIENT_ID")
    
    # Redis
    redis_url: str = Field(default="redis://localhost:6379", env="REDIS_URL")
    redis_db: int = Field(default=0, env="REDIS_DB")
    
    # ClickHouse
    clickhouse_host: str = Field(default="localhost", env="CLICKHOUSE_HOST")
    clickhouse_port: int = Field(default=9000, env="CLICKHOUSE_PORT")
    clickhouse_database: str = Field(default="liquidwatch", env="CLICKHOUSE_DATABASE")
    clickhouse_user: str = Field(default="default", env="CLICKHOUSE_USER")
    clickhouse_password: str = Field(default="", env="CLICKHOUSE_PASSWORD")
    
    # ML Model
    model_path: str = Field(default="./models/liquidation_predictor.onnx", env="MODEL_PATH")
    model_confidence_threshold: float = Field(default=0.75, env="MODEL_CONFIDENCE_THRESHOLD")
    
    # Alerting
    critical_threshold: float = Field(default=0.9, env="CRITICAL_THRESHOLD")
    high_threshold: float = Field(default=0.75, env="HIGH_THRESHOLD")
    medium_threshold: float = Field(default=0.5, env="MEDIUM_THRESHOLD")
    
    # Security
    secret_key: str = Field(env="SECRET_KEY")
    algorithm: str = Field(default="HS256", env="ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    
    # Monitoring
    prometheus_port: int = Field(default=9090, env="PROMETHEUS_PORT")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    # DeFi Protocols
    supported_protocols: list = Field(default=["aave_v3", "compound_v3", "makerdao"], env="SUPPORTED_PROTOCOLS")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


# Protocol-specific configurations
PROTOCOL_CONFIGS = {
    "aave_v3": {
        "address": "0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9",
        "liquidation_threshold": 0.8,
        "liquidation_penalty": 0.05,
        "health_factor_precision": 18,
    },
    "compound_v3": {
        "address": "0xc3d688B66703497DAA19211EEdff47fB25365b65",
        "liquidation_threshold": 0.9,
        "liquidation_penalty": 0.075,
        "health_factor_precision": 18,
    },
    "makerdao": {
        "address": "0x35D1b3F3D7966A1DFe207aa4514C12a259A0492B",
        "liquidation_threshold": 1.5,
        "liquidation_penalty": 0.13,
        "health_factor_precision": 18,
    }
}

# Asset configurations
ASSET_CONFIGS = {
    "WETH": {
        "address": "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",
        "decimals": 18,
        "price_feed": "chainlink_eth_usd",
    },
    "USDC": {
        "address": "0xA0b86a33E6441b8C4C8C8C8C8C8C8C8C8C8C8C8C",
        "decimals": 6,
        "price_feed": "chainlink_usdc_usd",
    },
    "USDT": {
        "address": "0xdAC17F958D2ee523a2206206994597C13D831ec7",
        "decimals": 6,
        "price_feed": "chainlink_usdt_usd",
    },
    "WBTC": {
        "address": "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599",
        "decimals": 8,
        "price_feed": "chainlink_btc_usd",
    }
}

# Kafka topics
KAFKA_TOPICS = {
    "raw_blockchain_data": "raw-blockchain-data",
    "standardized_defi_events": "standardized-defi-events",
    "defi_positions_health": "defi-positions-health",
    "liquidation_alpha_signals": "liquidation-alpha-signals",
    "price_feeds": "price-feeds",
    "system_alerts": "system-alerts",
} 