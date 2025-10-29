"""
Internal data entities for LiquidWatch Pro
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from decimal import Decimal
from dataclasses import dataclass, field
from enum import Enum


class SeverityLevel(Enum):
    """Alert severity levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RiskLevel(Enum):
    """Position risk levels"""
    SAFE = "safe"
    WARNING = "warning"
    DANGER = "danger"
    CRITICAL = "critical"


class EventType(Enum):
    """DeFi event types"""
    BORROW = "borrow"
    REPAY = "repay"
    SUPPLY = "supply"
    WITHDRAW = "withdraw"
    LIQUIDATE = "liquidate"
    TRANSFER = "transfer"


class SignalType(Enum):
    """Alpha signal types"""
    LIQUIDATION_ALERT = "liquidation_alert"
    ARBITRAGE = "arbitrage"
    RISK_MITIGATION = "risk_mitigation"
    WHALE_ACTIVITY = "whale_activity"


@dataclass
class BlockchainEvent:
    """Raw blockchain event"""
    block_number: int
    transaction_hash: str
    log_index: int
    contract_address: str
    topics: List[str]
    data: str
    timestamp: datetime
    removed: bool = False


@dataclass
class DecodedEvent:
    """Decoded DeFi event"""
    event_type: EventType
    protocol: str
    user_address: str
    asset: str
    amount: Decimal
    block_number: int
    transaction_hash: str
    timestamp: datetime
    log_index: int
    additional_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PositionState:
    """Current position state"""
    user_address: str
    protocol: str
    collateral_asset: str
    collateral_amount: Decimal
    borrowed_asset: str
    borrowed_amount: Decimal
    health_factor: Decimal
    liquidation_threshold: Decimal
    last_updated: datetime
    block_number: int
    transaction_hash: str
    is_active: bool = True


@dataclass
class PriceData:
    """Asset price data"""
    asset: str
    price_usd: Decimal
    timestamp: datetime
    source: str
    confidence: float = 1.0


@dataclass
class LiquidationPrediction:
    """ML model prediction"""
    user_address: str
    protocol: str
    probability: float
    confidence_score: float
    time_to_liquidation_minutes: Optional[int]
    value_at_risk_usd: Decimal
    contributing_factors: List[str]
    timestamp: datetime
    model_version: str


@dataclass
class Alert:
    """Liquidation alert"""
    id: str
    user_address: str
    protocol: str
    severity: SeverityLevel
    probability: float
    value_at_risk: Decimal
    time_to_liquidation: Optional[int]
    health_factor: Decimal
    collateral_asset: str
    borrowed_asset: str
    timestamp: datetime
    confidence_score: float
    contributing_factors: List[str]
    is_acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None


@dataclass
class AlphaSignal:
    """Alpha signal for trading"""
    signal_id: str
    signal_type: SignalType
    protocol: str
    user_address: str
    asset_pair: str
    action: str
    confidence: float
    expected_value: Optional[Decimal]
    risk_level: RiskLevel
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SystemMetrics:
    """System performance metrics"""
    total_positions_monitored: int
    high_risk_positions: int
    predicted_liquidations_24h: int
    total_value_at_risk: Decimal
    average_health_factor: float
    gas_price_gwei: int
    market_volatility: float
    total_tvl: Decimal
    timestamp: datetime


@dataclass
class ModelMetrics:
    """ML model performance metrics"""
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    total_predictions: int
    correct_predictions: int
    false_positives: int
    false_negatives: int
    last_updated: datetime
    model_version: str


@dataclass
class WhaleActivity:
    """Whale activity event"""
    address: str
    protocol: str
    activity_type: str
    asset: str
    amount: Decimal
    value_usd: Decimal
    timestamp: datetime
    transaction_hash: str
    is_whale: bool = True


@dataclass
class AssetRisk:
    """Asset risk assessment"""
    asset: str
    protocol: str
    liquidation_probability: float
    total_exposure: Decimal
    affected_positions: int
    average_health_factor: float
    price_volatility: float
    timestamp: datetime


@dataclass
class UserSession:
    """User session data"""
    user_id: str
    username: str
    session_id: str
    created_at: datetime
    expires_at: datetime
    is_active: bool = True
    last_activity: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Notification:
    """System notification"""
    id: str
    type: str
    title: str
    message: str
    severity: SeverityLevel
    timestamp: datetime
    is_read: bool = False
    user_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict) 