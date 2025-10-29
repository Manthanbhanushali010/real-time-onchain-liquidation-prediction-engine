"""
Pydantic schemas for API requests and responses
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from decimal import Decimal
from pydantic import BaseModel, Field, validator


class HealthFactor(BaseModel):
    """Health factor representation"""
    value: Decimal = Field(..., description="Health factor value")
    threshold: Decimal = Field(..., description="Liquidation threshold")
    is_at_risk: bool = Field(..., description="Whether position is at liquidation risk")
    risk_level: str = Field(..., description="Risk level: safe, warning, danger, critical")


class Position(BaseModel):
    """DeFi position representation"""
    user_address: str = Field(..., description="User wallet address")
    protocol: str = Field(..., description="DeFi protocol name")
    collateral_asset: str = Field(..., description="Collateral asset symbol")
    collateral_amount: Decimal = Field(..., description="Collateral amount")
    borrowed_asset: str = Field(..., description="Borrowed asset symbol")
    borrowed_amount: Decimal = Field(..., description="Borrowed amount")
    health_factor: HealthFactor = Field(..., description="Position health factor")
    timestamp: datetime = Field(..., description="Last update timestamp")
    block_number: int = Field(..., description="Block number")
    transaction_hash: str = Field(..., description="Transaction hash")


class LiquidationAlert(BaseModel):
    """Liquidation alert representation"""
    id: str = Field(..., description="Unique alert ID")
    user_address: str = Field(..., description="User wallet address")
    protocol: str = Field(..., description="DeFi protocol name")
    severity: str = Field(..., description="Alert severity: critical, high, medium")
    probability: float = Field(..., description="Liquidation probability (0-1)")
    value_at_risk: Decimal = Field(..., description="Value at risk in USD")
    time_to_liquidation: Optional[int] = Field(None, description="Estimated minutes to liquidation")
    health_factor: Decimal = Field(..., description="Current health factor")
    collateral_asset: str = Field(..., description="Collateral asset")
    borrowed_asset: str = Field(..., description="Borrowed asset")
    timestamp: datetime = Field(..., description="Alert timestamp")
    confidence_score: float = Field(..., description="Model confidence score")
    contributing_factors: List[str] = Field(default=[], description="Contributing risk factors")


class AlphaSignal(BaseModel):
    """Alpha signal for trading strategies"""
    signal_id: str = Field(..., description="Unique signal ID")
    signal_type: str = Field(..., description="Signal type: liquidation_alert, arbitrage, risk_mitigation")
    protocol: str = Field(..., description="DeFi protocol")
    user_address: str = Field(..., description="User address")
    asset_pair: str = Field(..., description="Asset pair")
    action: str = Field(..., description="Recommended action")
    confidence: float = Field(..., description="Signal confidence (0-1)")
    expected_value: Optional[Decimal] = Field(None, description="Expected value in USD")
    risk_level: str = Field(..., description="Risk level")
    timestamp: datetime = Field(..., description="Signal timestamp")
    metadata: Dict[str, Any] = Field(default={}, description="Additional metadata")


class MarketOverview(BaseModel):
    """Market overview data"""
    total_tvl: Decimal = Field(..., description="Total TVL across protocols")
    average_health_factor: float = Field(..., description="Average health factor")
    gas_price: int = Field(..., description="Current gas price in gwei")
    market_volatility: float = Field(..., description="Market volatility index")
    total_positions_monitored: int = Field(..., description="Total positions monitored")
    high_risk_positions: int = Field(..., description="High risk positions count")
    predicted_liquidations_24h: int = Field(..., description="Predicted liquidations in 24h")
    total_value_at_risk: Decimal = Field(..., description="Total value at risk")


class SystemStatus(BaseModel):
    """System status information"""
    data_feed: str = Field(..., description="Data feed status: online, offline, degraded")
    ml_model: str = Field(..., description="ML model status: online, offline, degraded")
    alerts: str = Field(..., description="Alert system status: online, offline, degraded")
    last_update: datetime = Field(..., description="Last system update")
    uptime: int = Field(..., description="System uptime in seconds")
    latency_ms: int = Field(..., description="Average processing latency")


class UserLogin(BaseModel):
    """User login request"""
    username: str = Field(..., description="Username")
    password: str = Field(..., description="Password")


class UserResponse(BaseModel):
    """User response"""
    username: str = Field(..., description="Username")
    email: Optional[str] = Field(None, description="Email")
    is_active: bool = Field(..., description="Whether user is active")
    created_at: datetime = Field(..., description="Account creation time")


class Token(BaseModel):
    """Authentication token"""
    access_token: str = Field(..., description="JWT access token")
    token_type: str = Field(default="bearer", description="Token type")


class AlertFilter(BaseModel):
    """Alert filtering parameters"""
    severity: Optional[str] = Field(None, description="Filter by severity")
    protocol: Optional[str] = Field(None, description="Filter by protocol")
    min_probability: Optional[float] = Field(None, description="Minimum probability")
    max_probability: Optional[float] = Field(None, description="Maximum probability")
    min_value: Optional[Decimal] = Field(None, description="Minimum value at risk")
    max_value: Optional[Decimal] = Field(None, description="Maximum value at risk")
    start_time: Optional[datetime] = Field(None, description="Start time filter")
    end_time: Optional[datetime] = Field(None, description="End time filter")


class PositionDetails(BaseModel):
    """Detailed position information"""
    position: Position = Field(..., description="Position data")
    price_history: List[Dict[str, Any]] = Field(default=[], description="Price history")
    health_factor_history: List[Dict[str, Any]] = Field(default=[], description="Health factor history")
    transaction_history: List[Dict[str, Any]] = Field(default=[], description="Transaction history")
    risk_analysis: Dict[str, Any] = Field(default={}, description="Risk analysis")
    recommendations: List[str] = Field(default=[], description="Recommendations")


class ModelPerformance(BaseModel):
    """ML model performance metrics"""
    accuracy: float = Field(..., description="Model accuracy")
    precision: float = Field(..., description="Model precision")
    recall: float = Field(..., description="Model recall")
    f1_score: float = Field(..., description="F1 score")
    total_predictions: int = Field(..., description="Total predictions made")
    correct_predictions: int = Field(..., description="Correct predictions")
    false_positives: int = Field(..., description="False positives")
    false_negatives: int = Field(..., description="False negatives")
    last_updated: datetime = Field(..., description="Last metrics update")


class WhaleActivity(BaseModel):
    """Whale activity information"""
    address: str = Field(..., description="Whale address")
    protocol: str = Field(..., description="Protocol")
    activity_type: str = Field(..., description="Activity type: deposit, withdraw, borrow, repay")
    asset: str = Field(..., description="Asset involved")
    amount: Decimal = Field(..., description="Amount")
    value_usd: Decimal = Field(..., description="Value in USD")
    timestamp: datetime = Field(..., description="Activity timestamp")
    transaction_hash: str = Field(..., description="Transaction hash")


class TopRiskyAsset(BaseModel):
    """Top risky asset information"""
    asset: str = Field(..., description="Asset symbol")
    protocol: str = Field(..., description="Protocol")
    liquidation_probability: float = Field(..., description="Liquidation probability")
    total_exposure: Decimal = Field(..., description="Total exposure")
    affected_positions: int = Field(..., description="Number of affected positions")
    average_health_factor: float = Field(..., description="Average health factor")
    price_volatility: float = Field(..., description="Price volatility") 