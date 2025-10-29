"""
Main FastAPI application for LiquidWatch Pro
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import List, Optional
from datetime import datetime, timedelta
from decimal import Decimal

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import redis.asyncio as redis
from kafka import KafkaConsumer
import json

from .config import settings
from .models.schemas import (
    LiquidationAlert, MarketOverview, SystemStatus, UserLogin, Token,
    AlertFilter, PositionDetails, ModelPerformance, WhaleActivity, TopRiskyAsset
)
from .models.entities import PositionState, Alert, SeverityLevel
from .services.blockchain_ingestor import BlockchainIngestor
from .services.event_processor import EventProcessor
from .services.position_tracker import PositionTracker
from .services.ml_predictor import MLPredictor
from .services.alpha_signal_generator import AlphaSignalGenerator


# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Security
security = HTTPBearer()

# Global service instances
blockchain_ingestor: Optional[BlockchainIngestor] = None
event_processor: Optional[EventProcessor] = None
position_tracker: Optional[PositionTracker] = None
ml_predictor: Optional[MLPredictor] = None
alpha_signal_generator: Optional[AlphaSignalGenerator] = None
redis_client: Optional[redis.Redis] = None

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                # Remove dead connections
                self.active_connections.remove(connection)

manager = ConnectionManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global blockchain_ingestor, event_processor, position_tracker, ml_predictor, alpha_signal_generator, redis_client
    
    # Startup
    logger.info("Starting LiquidWatch Pro API")
    
    try:
        # Initialize Redis
        redis_client = redis.from_url(settings.redis_url)
        await redis_client.ping()
        logger.info("Redis connected")
        
        # Initialize services
        blockchain_ingestor = BlockchainIngestor()
        event_processor = EventProcessor()
        position_tracker = PositionTracker()
        ml_predictor = MLPredictor()
        alpha_signal_generator = AlphaSignalGenerator()
        
        # Start services
        await asyncio.gather(
            blockchain_ingestor.start(),
            event_processor.start(),
            position_tracker.start(),
            ml_predictor.start(),
            alpha_signal_generator.start()
        )
        
        logger.info("All services started successfully")
        
    except Exception as e:
        logger.error(f"Failed to start services: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down LiquidWatch Pro API")
    
    try:
        # Stop services
        await asyncio.gather(
            blockchain_ingestor.stop(),
            event_processor.stop(),
            position_tracker.stop(),
            ml_predictor.stop(),
            alpha_signal_generator.stop()
        )
        
        # Close Redis
        if redis_client:
            await redis_client.close()
            
        logger.info("All services stopped successfully")
        
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")


# Create FastAPI app
app = FastAPI(
    title="LiquidWatch Pro API",
    description="Real-time On-Chain Liquidation Prediction Engine API",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Authentication
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Simple authentication for demo"""
    # In production, implement proper JWT validation
    if credentials.credentials == "demo_token":
        return {"username": "demo_user", "role": "admin"}
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials"
    )


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0"
    }


# Authentication endpoints
@app.post("/auth/login", response_model=Token)
async def login(user_credentials: UserLogin):
    """User login endpoint"""
    # Simple authentication for demo
    if user_credentials.username == "admin" and user_credentials.password == "admin":
        return Token(
            access_token="demo_token",
            token_type="bearer"
        )
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid credentials"
    )


# System status endpoint
@app.get("/system/status", response_model=SystemStatus)
async def get_system_status():
    """Get system status"""
    try:
        # Get service statuses
        blockchain_status = blockchain_ingestor.get_status() if blockchain_ingestor else {}
        event_status = event_processor.get_status() if event_processor else {}
        position_status = position_tracker.get_status() if position_tracker else {}
        ml_status = ml_predictor.get_status() if ml_predictor else {}
        alpha_status = alpha_signal_generator.get_status() if alpha_signal_generator else {}
        
        return SystemStatus(
            data_feed="online" if blockchain_status.get("websocket_connected", False) else "offline",
            ml_model="online" if ml_status.get("model_loaded", False) else "offline",
            alerts="online" if alpha_status.get("is_running", False) else "offline",
            last_update=datetime.utcnow(),
            uptime=3600,  # Demo value
            latency_ms=50  # Demo value
        )
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        raise HTTPException(status_code=500, detail="Failed to get system status")


# Market overview endpoint
@app.get("/market/overview", response_model=MarketOverview)
async def get_market_overview():
    """Get market overview data"""
    try:
        # Get position data
        positions = await position_tracker.get_all_positions() if position_tracker else []
        
        # Calculate metrics
        total_positions = len(positions)
        high_risk_positions = len([p for p in positions if float(p.health_factor) < 1.3])
        
        # Calculate total TVL (simplified)
        total_tvl = sum(
            float(p.collateral_amount) * 2000  # Simplified price calculation
            for p in positions
        )
        
        # Calculate average health factor
        if positions:
            avg_health_factor = sum(float(p.health_factor) for p in positions) / len(positions)
        else:
            avg_health_factor = 2.0
        
        return MarketOverview(
            total_tvl=Decimal(str(total_tvl)),
            average_health_factor=avg_health_factor,
            gas_price=50,  # Demo value
            market_volatility=0.05,  # Demo value
            total_positions_monitored=total_positions,
            high_risk_positions=high_risk_positions,
            predicted_liquidations_24h=high_risk_positions // 2,  # Demo calculation
            total_value_at_risk=Decimal(str(high_risk_positions * 100000))  # Demo value
        )
    except Exception as e:
        logger.error(f"Error getting market overview: {e}")
        raise HTTPException(status_code=500, detail="Failed to get market overview")


# Alerts endpoints
@app.get("/alerts", response_model=List[LiquidationAlert])
async def get_alerts(
    severity: Optional[str] = None,
    protocol: Optional[str] = None,
    limit: int = 100,
    current_user: dict = Depends(get_current_user)
):
    """Get liquidation alerts"""
    try:
        # Get alerts from Redis
        alert_keys = await redis_client.keys("alert:*")
        alerts = []
        
        for key in alert_keys[:limit]:
            alert_data = await redis_client.get(key)
            if alert_data:
                alert_dict = json.loads(alert_data)
                
                # Apply filters
                if severity and alert_dict.get("severity") != severity:
                    continue
                if protocol and alert_dict.get("protocol") != protocol:
                    continue
                    
                alerts.append(LiquidationAlert(**alert_dict))
        
        return alerts
    except Exception as e:
        logger.error(f"Error getting alerts: {e}")
        raise HTTPException(status_code=500, detail="Failed to get alerts")


@app.get("/alerts/{alert_id}", response_model=LiquidationAlert)
async def get_alert(alert_id: str, current_user: dict = Depends(get_current_user)):
    """Get specific alert by ID"""
    try:
        alert_data = await redis_client.get(f"alert:{alert_id}")
        if not alert_data:
            raise HTTPException(status_code=404, detail="Alert not found")
            
        alert_dict = json.loads(alert_data)
        return LiquidationAlert(**alert_dict)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting alert: {e}")
        raise HTTPException(status_code=500, detail="Failed to get alert")


# Positions endpoints
@app.get("/positions", response_model=List[dict])
async def get_positions(
    protocol: Optional[str] = None,
    min_health_factor: Optional[float] = None,
    max_health_factor: Optional[float] = None,
    limit: int = 100,
    current_user: dict = Depends(get_current_user)
):
    """Get DeFi positions"""
    try:
        if not position_tracker:
            return []
            
        positions = await position_tracker.get_all_positions()
        
        # Apply filters
        if protocol:
            positions = [p for p in positions if p.protocol == protocol]
        if min_health_factor is not None:
            positions = [p for p in positions if float(p.health_factor) >= min_health_factor]
        if max_health_factor is not None:
            positions = [p for p in positions if float(p.health_factor) <= max_health_factor]
        
        # Convert to dict format
        position_dicts = []
        for position in positions[:limit]:
            position_dicts.append({
                "user_address": position.user_address,
                "protocol": position.protocol,
                "collateral_asset": position.collateral_asset,
                "collateral_amount": str(position.collateral_amount),
                "borrowed_asset": position.borrowed_asset,
                "borrowed_amount": str(position.borrowed_amount),
                "health_factor": str(position.health_factor),
                "is_active": position.is_active,
                "last_updated": position.last_updated.isoformat()
            })
        
        return position_dicts
    except Exception as e:
        logger.error(f"Error getting positions: {e}")
        raise HTTPException(status_code=500, detail="Failed to get positions")


@app.get("/positions/{user_address}/{protocol}", response_model=PositionDetails)
async def get_position_details(
    user_address: str,
    protocol: str,
    current_user: dict = Depends(get_current_user)
):
    """Get detailed position information"""
    try:
        if not position_tracker:
            raise HTTPException(status_code=404, detail="Position not found")
            
        position = await position_tracker.get_position(user_address, protocol)
        if not position:
            raise HTTPException(status_code=404, detail="Position not found")
        
        # Create position details
        position_details = PositionDetails(
            position={
                "user_address": position.user_address,
                "protocol": position.protocol,
                "collateral_asset": position.collateral_asset,
                "collateral_amount": str(position.collateral_amount),
                "borrowed_asset": position.borrowed_asset,
                "borrowed_amount": str(position.borrowed_amount),
                "health_factor": {
                    "value": str(position.health_factor),
                    "threshold": str(position.liquidation_threshold),
                    "is_at_risk": float(position.health_factor) < 1.5,
                    "risk_level": "critical" if float(position.health_factor) < 1.1 else "warning"
                },
                "timestamp": position.last_updated,
                "block_number": position.block_number,
                "transaction_hash": position.transaction_hash
            },
            price_history=[],  # Demo data
            health_factor_history=[],  # Demo data
            transaction_history=[],  # Demo data
            risk_analysis={
                "liquidation_probability": 0.3 if float(position.health_factor) < 1.3 else 0.1,
                "risk_factors": ["Low health factor", "Market volatility"],
                "recommendations": ["Monitor closely", "Consider reducing exposure"]
            },
            recommendations=["Monitor position", "Set up alerts"]
        )
        
        return position_details
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting position details: {e}")
        raise HTTPException(status_code=500, detail="Failed to get position details")


# Model performance endpoint
@app.get("/model/performance", response_model=ModelPerformance)
async def get_model_performance(current_user: dict = Depends(get_current_user)):
    """Get ML model performance metrics"""
    try:
        # Demo performance metrics
        return ModelPerformance(
            accuracy=0.87,
            precision=0.82,
            recall=0.91,
            f1_score=0.86,
            total_predictions=15420,
            correct_predictions=13415,
            false_positives=2456,
            false_negatives=1205,
            last_updated=datetime.utcnow(),
            model_version="1.0.0"
        )
    except Exception as e:
        logger.error(f"Error getting model performance: {e}")
        raise HTTPException(status_code=500, detail="Failed to get model performance")


# Whale activity endpoint
@app.get("/whales/activity", response_model=List[WhaleActivity])
async def get_whale_activity(
    limit: int = 50,
    current_user: dict = Depends(get_current_user)
):
    """Get whale activity feed"""
    try:
        # Demo whale activity data
        whale_activities = []
        for i in range(min(limit, 10)):
            whale_activities.append(WhaleActivity(
                address=f"0x1234567890abcdef{i}",
                protocol="aave_v3",
                activity_type="borrow",
                asset="WETH",
                amount=Decimal("100.0"),
                value_usd=Decimal("200000.0"),
                timestamp=datetime.utcnow() - timedelta(hours=i),
                transaction_hash=f"0xabcdef1234567890{i}"
            ))
        
        return whale_activities
    except Exception as e:
        logger.error(f"Error getting whale activity: {e}")
        raise HTTPException(status_code=500, detail="Failed to get whale activity")


# Top risky assets endpoint
@app.get("/assets/risky", response_model=List[TopRiskyAsset])
async def get_top_risky_assets(
    limit: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """Get top risky assets"""
    try:
        # Demo risky assets data
        risky_assets = []
        assets = ["WETH", "WBTC", "LINK", "UNI", "AAVE"]
        
        for i, asset in enumerate(assets[:limit]):
            risky_assets.append(TopRiskyAsset(
                asset=asset,
                protocol="aave_v3",
                liquidation_probability=0.3 - (i * 0.05),
                total_exposure=Decimal(str(1000000 - (i * 100000))),
                affected_positions=100 - (i * 10),
                average_health_factor=1.2 + (i * 0.1),
                price_volatility=0.05 + (i * 0.01)
            ))
        
        return risky_assets
    except Exception as e:
        logger.error(f"Error getting risky assets: {e}")
        raise HTTPException(status_code=500, detail="Failed to get risky assets")


# WebSocket endpoint for real-time updates
@app.websocket("/ws/alerts")
async def websocket_alerts(websocket: WebSocket):
    """WebSocket endpoint for real-time alert updates"""
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive and send periodic updates
            await asyncio.sleep(5)
            
            # Send demo alert updates
            demo_alert = {
                "type": "alert_update",
                "data": {
                    "id": f"alert_{int(datetime.utcnow().timestamp())}",
                    "severity": "high",
                    "protocol": "aave_v3",
                    "user_address": "0x1234567890abcdef",
                    "probability": 0.85,
                    "value_at_risk": "500000",
                    "timestamp": datetime.utcnow().isoformat()
                }
            }
            
            await websocket.send_text(json.dumps(demo_alert))
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)


@app.websocket("/ws/market")
async def websocket_market(websocket: WebSocket):
    """WebSocket endpoint for real-time market updates"""
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive and send periodic updates
            await asyncio.sleep(10)
            
            # Send demo market updates
            demo_market = {
                "type": "market_update",
                "data": {
                    "total_tvl": "1500000000",
                    "average_health_factor": 1.8,
                    "gas_price": 45,
                    "market_volatility": 0.04,
                    "timestamp": datetime.utcnow().isoformat()
                }
            }
            
            await websocket.send_text(json.dumps(demo_market))
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug
    ) 