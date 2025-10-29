"""
Position tracking and health factor calculation service
"""

import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from decimal import Decimal
from kafka import KafkaConsumer, KafkaProducer
from kafka.errors import KafkaError
import redis.asyncio as redis

from ..config import settings, KAFKA_TOPICS, PROTOCOL_CONFIGS, ASSET_CONFIGS
from ..models.entities import PositionState, PriceData, EventType, DecodedEvent


class PositionTracker:
    """Real-time position tracking and health factor calculation service"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.consumer: Optional[KafkaConsumer] = None
        self.producer: Optional[KafkaProducer] = None
        self.redis_client: Optional[redis.Redis] = None
        self.is_running = False
        
        # In-memory position cache (for performance)
        self.positions: Dict[str, Dict[str, PositionState]] = {}
        
        # Price cache
        self.prices: Dict[str, PriceData] = {}
        
    async def start(self):
        """Start the position tracking service"""
        self.logger.info("Starting position tracking service")
        
        # Initialize Redis
        await self._init_redis()
        
        # Initialize Kafka
        await self._init_kafka()
        
        # Load existing positions from Redis
        await self._load_positions_from_redis()
        
        self.is_running = True
        
        # Start processing events
        await self._process_events()
        
    async def stop(self):
        """Stop the position tracking service"""
        self.logger.info("Stopping position tracking service")
        self.is_running = False
        
        if self.consumer:
            self.consumer.close()
            
        if self.producer:
            self.producer.close()
            
        if self.redis_client:
            await self.redis_client.close()
            
    async def _init_redis(self):
        """Initialize Redis connection"""
        try:
            self.redis_client = redis.from_url(settings.redis_url)
            await self.redis_client.ping()
            self.logger.info("Redis connection established")
        except Exception as e:
            self.logger.error(f"Failed to connect to Redis: {e}")
            raise
            
    async def _init_kafka(self):
        """Initialize Kafka consumer and producer"""
        try:
            # Consumer for standardized DeFi events
            self.consumer = KafkaConsumer(
                KAFKA_TOPICS["standardized_defi_events"],
                bootstrap_servers=settings.kafka_bootstrap_servers,
                client_id=f"{settings.kafka_client_id}-position-tracker",
                group_id=f"{settings.kafka_client_id}-position-tracker-group",
                auto_offset_reset='latest',
                enable_auto_commit=True,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                key_deserializer=lambda k: k.decode('utf-8') if k else None
            )
            
            # Producer for position health updates
            self.producer = KafkaProducer(
                bootstrap_servers=settings.kafka_bootstrap_servers,
                client_id=f"{settings.kafka_client_id}-position-tracker-producer",
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                acks='all',
                retries=3
            )
            
            self.logger.info("Kafka consumer and producer initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Kafka: {e}")
            raise
            
    async def _load_positions_from_redis(self):
        """Load existing positions from Redis"""
        try:
            position_keys = await self.redis_client.keys("position:*")
            
            for key in position_keys:
                position_data = await self.redis_client.get(key)
                if position_data:
                    position_dict = json.loads(position_data)
                    position = self._dict_to_position_state(position_dict)
                    
                    user_address = position.user_address
                    if user_address not in self.positions:
                        self.positions[user_address] = {}
                        
                    self.positions[user_address][position.protocol] = position
                    
            self.logger.info(f"Loaded {len(position_keys)} positions from Redis")
            
        except Exception as e:
            self.logger.error(f"Error loading positions from Redis: {e}")
            
    async def _process_events(self):
        """Process incoming DeFi events"""
        try:
            for message in self.consumer:
                if not self.is_running:
                    break
                    
                try:
                    event_data = message.value
                    await self._process_event(event_data)
                    
                except Exception as e:
                    self.logger.error(f"Error processing event: {e}")
                    
        except Exception as e:
            self.logger.error(f"Error in event processing loop: {e}")
            
    async def _process_event(self, event_data: Dict[str, Any]):
        """Process a single DeFi event"""
        try:
            event_type = EventType(event_data.get("event_type"))
            user_address = event_data.get("user_address")
            protocol = event_data.get("protocol")
            asset = event_data.get("asset")
            amount = Decimal(event_data.get("amount", "0"))
            
            if not all([user_address, protocol, asset]):
                return
                
            # Update position based on event type
            await self._update_position(event_type, user_address, protocol, asset, amount, event_data)
            
        except Exception as e:
            self.logger.error(f"Error processing event: {e}")
            
    async def _update_position(self, event_type: EventType, user_address: str, protocol: str, 
                             asset: str, amount: Decimal, event_data: Dict[str, Any]):
        """Update position based on event type"""
        try:
            # Get or create position
            position = await self._get_or_create_position(user_address, protocol)
            
            # Update position based on event type
            if event_type == EventType.BORROW:
                await self._handle_borrow_event(position, asset, amount, event_data)
            elif event_type == EventType.REPAY:
                await self._handle_repay_event(position, asset, amount, event_data)
            elif event_type == EventType.SUPPLY:
                await self._handle_supply_event(position, asset, amount, event_data)
            elif event_type == EventType.WITHDRAW:
                await self._handle_withdraw_event(position, asset, amount, event_data)
            elif event_type == EventType.LIQUIDATE:
                await self._handle_liquidation_event(position, asset, amount, event_data)
                
            # Calculate and update health factor
            await self._update_health_factor(position)
            
            # Save position to Redis
            await self._save_position_to_redis(position)
            
            # Publish position update
            await self._publish_position_update(position)
            
        except Exception as e:
            self.logger.error(f"Error updating position: {e}")
            
    async def _get_or_create_position(self, user_address: str, protocol: str) -> PositionState:
        """Get existing position or create new one"""
        if user_address not in self.positions:
            self.positions[user_address] = {}
            
        if protocol not in self.positions[user_address]:
            # Create new position
            position = PositionState(
                user_address=user_address,
                protocol=protocol,
                collateral_asset="",
                collateral_amount=Decimal("0"),
                borrowed_asset="",
                borrowed_amount=Decimal("0"),
                health_factor=Decimal("0"),
                liquidation_threshold=Decimal(PROTOCOL_CONFIGS[protocol]["liquidation_threshold"]),
                last_updated=datetime.utcnow(),
                block_number=0,
                transaction_hash="",
                is_active=True
            )
            self.positions[user_address][protocol] = position
        else:
            position = self.positions[user_address][protocol]
            
        return position
        
    async def _handle_borrow_event(self, position: PositionState, asset: str, amount: Decimal, event_data: Dict[str, Any]):
        """Handle borrow event"""
        position.borrowed_asset = asset
        position.borrowed_amount += amount
        position.last_updated = datetime.fromisoformat(event_data.get("timestamp", datetime.utcnow().isoformat()))
        position.block_number = event_data.get("block_number", 0)
        position.transaction_hash = event_data.get("transaction_hash", "")
        
    async def _handle_repay_event(self, position: PositionState, asset: str, amount: Decimal, event_data: Dict[str, Any]):
        """Handle repay event"""
        if position.borrowed_asset == asset:
            position.borrowed_amount = max(Decimal("0"), position.borrowed_amount - amount)
            position.last_updated = datetime.fromisoformat(event_data.get("timestamp", datetime.utcnow().isoformat()))
            position.block_number = event_data.get("block_number", 0)
            position.transaction_hash = event_data.get("transaction_hash", "")
            
    async def _handle_supply_event(self, position: PositionState, asset: str, amount: Decimal, event_data: Dict[str, Any]):
        """Handle supply event"""
        position.collateral_asset = asset
        position.collateral_amount += amount
        position.last_updated = datetime.fromisoformat(event_data.get("timestamp", datetime.utcnow().isoformat()))
        position.block_number = event_data.get("block_number", 0)
        position.transaction_hash = event_data.get("transaction_hash", "")
        
    async def _handle_withdraw_event(self, position: PositionState, asset: str, amount: Decimal, event_data: Dict[str, Any]):
        """Handle withdraw event"""
        if position.collateral_asset == asset:
            position.collateral_amount = max(Decimal("0"), position.collateral_amount - amount)
            position.last_updated = datetime.fromisoformat(event_data.get("timestamp", datetime.utcnow().isoformat()))
            position.block_number = event_data.get("block_number", 0)
            position.transaction_hash = event_data.get("transaction_hash", "")
            
    async def _handle_liquidation_event(self, position: PositionState, asset: str, amount: Decimal, event_data: Dict[str, Any]):
        """Handle liquidation event"""
        # Mark position as inactive
        position.is_active = False
        position.last_updated = datetime.fromisoformat(event_data.get("timestamp", datetime.utcnow().isoformat()))
        position.block_number = event_data.get("block_number", 0)
        position.transaction_hash = event_data.get("transaction_hash", "")
        
    async def _update_health_factor(self, position: PositionState):
        """Calculate and update health factor"""
        try:
            if position.borrowed_amount <= 0:
                position.health_factor = Decimal("999")  # Safe if no debt
                return
                
            # Get current prices
            collateral_price = await self._get_asset_price(position.collateral_asset)
            borrowed_price = await self._get_asset_price(position.borrowed_asset)
            
            if collateral_price <= 0 or borrowed_price <= 0:
                self.logger.warning(f"Invalid prices for position {position.user_address}")
                return
                
            # Calculate health factor
            # Health Factor = (Collateral Value * Liquidation Threshold) / Borrowed Value
            collateral_value = position.collateral_amount * collateral_price
            borrowed_value = position.borrowed_amount * borrowed_price
            
            if borrowed_value > 0:
                health_factor = (collateral_value * position.liquidation_threshold) / borrowed_value
                position.health_factor = health_factor
            else:
                position.health_factor = Decimal("999")
                
        except Exception as e:
            self.logger.error(f"Error calculating health factor: {e}")
            
    async def _get_asset_price(self, asset: str) -> Decimal:
        """Get current asset price"""
        try:
            # Check cache first
            if asset in self.prices:
                price_data = self.prices[asset]
                # Check if price is recent (within 5 minutes)
                if (datetime.utcnow() - price_data.timestamp).total_seconds() < 300:
                    return price_data.price_usd
                    
            # Get price from external source (simplified for demo)
            # In production, this would connect to price feeds like Chainlink
            price = await self._fetch_asset_price(asset)
            
            # Cache the price
            self.prices[asset] = PriceData(
                asset=asset,
                price_usd=price,
                timestamp=datetime.utcnow(),
                source="external_feed"
            )
            
            return price
            
        except Exception as e:
            self.logger.error(f"Error getting asset price for {asset}: {e}")
            return Decimal("0")
            
    async def _fetch_asset_price(self, asset: str) -> Decimal:
        """Fetch asset price from external source"""
        # Simplified price fetching for demo
        # In production, this would connect to real price feeds
        price_mapping = {
            "WETH": Decimal("2000.00"),
            "USDC": Decimal("1.00"),
            "USDT": Decimal("1.00"),
            "WBTC": Decimal("40000.00"),
            "DAI": Decimal("1.00"),
            "LINK": Decimal("15.00"),
            "UNI": Decimal("8.00"),
            "AAVE": Decimal("100.00"),
            "COMP": Decimal("50.00")
        }
        
        return price_mapping.get(asset, Decimal("1.00"))
        
    async def _save_position_to_redis(self, position: PositionState):
        """Save position to Redis"""
        try:
            key = f"position:{position.user_address}:{position.protocol}"
            position_dict = self._position_state_to_dict(position)
            await self.redis_client.set(key, json.dumps(position_dict))
            
        except Exception as e:
            self.logger.error(f"Error saving position to Redis: {e}")
            
    async def _publish_position_update(self, position: PositionState):
        """Publish position update to Kafka"""
        try:
            position_data = {
                "user_address": position.user_address,
                "protocol": position.protocol,
                "collateral_asset": position.collateral_asset,
                "collateral_amount": str(position.collateral_amount),
                "borrowed_asset": position.borrowed_asset,
                "borrowed_amount": str(position.borrowed_amount),
                "health_factor": str(position.health_factor),
                "liquidation_threshold": str(position.liquidation_threshold),
                "is_active": position.is_active,
                "last_updated": position.last_updated.isoformat(),
                "block_number": position.block_number,
                "transaction_hash": position.transaction_hash
            }
            
            if self.producer:
                future = self.producer.send(
                    KAFKA_TOPICS["defi_positions_health"],
                    value=position_data,
                    key=position.user_address
                )
                
                # Wait for the send to complete
                record_metadata = future.get(timeout=10)
                
                self.logger.debug(
                    f"Published position update for user {position.user_address} "
                    f"health factor: {position.health_factor}"
                )
                
        except KafkaError as e:
            self.logger.error(f"Kafka publish error: {e}")
        except Exception as e:
            self.logger.error(f"Error publishing position update: {e}")
            
    def _position_state_to_dict(self, position: PositionState) -> Dict[str, Any]:
        """Convert PositionState to dictionary"""
        return {
            "user_address": position.user_address,
            "protocol": position.protocol,
            "collateral_asset": position.collateral_asset,
            "collateral_amount": str(position.collateral_amount),
            "borrowed_asset": position.borrowed_asset,
            "borrowed_amount": str(position.borrowed_amount),
            "health_factor": str(position.health_factor),
            "liquidation_threshold": str(position.liquidation_threshold),
            "is_active": position.is_active,
            "last_updated": position.last_updated.isoformat(),
            "block_number": position.block_number,
            "transaction_hash": position.transaction_hash
        }
        
    def _dict_to_position_state(self, position_dict: Dict[str, Any]) -> PositionState:
        """Convert dictionary to PositionState"""
        return PositionState(
            user_address=position_dict["user_address"],
            protocol=position_dict["protocol"],
            collateral_asset=position_dict["collateral_asset"],
            collateral_amount=Decimal(position_dict["collateral_amount"]),
            borrowed_asset=position_dict["borrowed_asset"],
            borrowed_amount=Decimal(position_dict["borrowed_amount"]),
            health_factor=Decimal(position_dict["health_factor"]),
            liquidation_threshold=Decimal(position_dict["liquidation_threshold"]),
            is_active=position_dict["is_active"],
            last_updated=datetime.fromisoformat(position_dict["last_updated"]),
            block_number=position_dict["block_number"],
            transaction_hash=position_dict["transaction_hash"]
        )
        
    async def get_position(self, user_address: str, protocol: str) -> Optional[PositionState]:
        """Get position for specific user and protocol"""
        return self.positions.get(user_address, {}).get(protocol)
        
    async def get_all_positions(self) -> List[PositionState]:
        """Get all active positions"""
        positions = []
        for user_positions in self.positions.values():
            for position in user_positions.values():
                if position.is_active:
                    positions.append(position)
        return positions
        
    async def get_positions_by_health_factor(self, min_health_factor: Decimal, max_health_factor: Decimal) -> List[PositionState]:
        """Get positions within health factor range"""
        positions = []
        for user_positions in self.positions.values():
            for position in user_positions.values():
                if (position.is_active and 
                    min_health_factor <= position.health_factor <= max_health_factor):
                    positions.append(position)
        return positions
        
    def get_status(self) -> Dict[str, Any]:
        """Get service status"""
        total_positions = sum(len(user_positions) for user_positions in self.positions.values())
        active_positions = sum(
            sum(1 for pos in user_positions.values() if pos.is_active)
            for user_positions in self.positions.values()
        )
        
        return {
            "is_running": self.is_running,
            "kafka_consumer_ready": self.consumer is not None,
            "kafka_producer_ready": self.producer is not None,
            "redis_connected": self.redis_client is not None,
            "total_positions": total_positions,
            "active_positions": active_positions,
            "cached_prices": len(self.prices)
        } 