"""
Simplified Configuration for LiquidWatch Pro Production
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
    debug: bool = Field(default=False)
    
    # API
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    
    # Blockchain
    ethereum_rpc_url: str = Field(default="https://rpc.ankr.com/eth")
    ethereum_ws_url: str = Field(default="wss://rpc.ankr.com/eth/ws")
    
    # Redis (optional for local production)
    redis_url: str = Field(default="redis://localhost:6379")
    
    # ML Model
    ml_model_path: str = Field(default="models/liquidation_model.pkl")
    ml_scaler_path: str = Field(default="models/scaler.pkl")
    ml_confidence_threshold: float = Field(default=0.7)
    
    # Alert settings
    alert_critical_threshold: float = Field(default=0.8)
    alert_high_threshold: float = Field(default=0.6)
    alert_medium_threshold: float = Field(default=0.4)
    alert_low_threshold: float = Field(default=0.2)
    
    # Security
    jwt_secret_key: str = Field(default="liquidwatch-prod-secret-key-2024")
    jwt_algorithm: str = Field(default="HS256")
    jwt_access_token_expire_minutes: int = Field(default=60)
    
    # CORS
    allowed_origins: list = Field(default=["http://localhost:3000", "http://127.0.0.1:3000"])
    
    # Performance
    max_concurrent_requests: int = Field(default=100)
    request_timeout: int = Field(default=30)
    price_update_interval: int = Field(default=60)
    position_update_interval: int = Field(default=30)
    
    # Feature flags
    feature_real_blockchain: bool = Field(default=True)
    feature_ml_predictions: bool = Field(default=True)
    feature_whale_monitoring: bool = Field(default=True)
    
    model_config = {
        "env_file": ".env",
        "case_sensitive": False,
        "extra": "ignore"
    }


# Global settings instance
settings = Settings()


# Protocol-specific configurations
PROTOCOL_CONFIGS = {
    "aave_v3": {
        "address": "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2",
        "liquidation_threshold": 0.8,
        "liquidation_penalty": 0.05,
        "health_factor_precision": 18,
    },
    "compound_v3": {
        "address": "0xc3d688B66703497DAA19211EEdff47f25384cdc3",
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

