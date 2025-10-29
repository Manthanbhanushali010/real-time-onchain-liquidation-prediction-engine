"""
Alpha signal generator service
"""

import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from decimal import Decimal
from kafka import KafkaConsumer, KafkaProducer
from kafka.errors import KafkaError

from ..config import settings, KAFKA_TOPICS
from ..models.entities import LiquidationPrediction, AlphaSignal, SignalType, RiskLevel


class AlphaSignalGenerator:
    """Alpha signal generator for trading strategies"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.consumer: Optional[KafkaConsumer] = None
        self.producer: Optional[KafkaProducer] = None
        self.is_running = False
        
        # Signal thresholds
        self.critical_threshold = settings.critical_threshold
        self.high_threshold = settings.high_threshold
        self.medium_threshold = settings.medium_threshold
        
        # Signal deduplication
        self.recent_signals: Dict[str, datetime] = {}
        self.deduplication_window = 300  # 5 minutes
        
    async def start(self):
        """Start the alpha signal generator service"""
        self.logger.info("Starting alpha signal generator service")
        
        # Initialize Kafka
        await self._init_kafka()
        
        self.is_running = True
        
        # Start processing events
        await self._process_events()
        
    async def stop(self):
        """Stop the alpha signal generator service"""
        self.logger.info("Stopping alpha signal generator service")
        self.is_running = False
        
        if self.consumer:
            self.consumer.close()
            
        if self.producer:
            self.producer.close()
            
    async def _init_kafka(self):
        """Initialize Kafka consumer and producer"""
        try:
            # Consumer for liquidation predictions
            self.consumer = KafkaConsumer(
                KAFKA_TOPICS["liquidation_alpha_signals"],
                bootstrap_servers=settings.kafka_bootstrap_servers,
                client_id=f"{settings.kafka_client_id}-alpha-signal-generator",
                group_id=f"{settings.kafka_client_id}-alpha-signal-generator-group",
                auto_offset_reset='latest',
                enable_auto_commit=True,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                key_deserializer=lambda k: k.decode('utf-8') if k else None
            )
            
            # Producer for alpha signals
            self.producer = KafkaProducer(
                bootstrap_servers=settings.kafka_bootstrap_servers,
                client_id=f"{settings.kafka_client_id}-alpha-signal-generator-producer",
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                acks='all',
                retries=3
            )
            
            self.logger.info("Kafka consumer and producer initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Kafka: {e}")
            raise
            
    async def _process_events(self):
        """Process incoming liquidation predictions"""
        try:
            for message in self.consumer:
                if not self.is_running:
                    break
                    
                try:
                    prediction_data = message.value
                    await self._process_prediction(prediction_data)
                    
                except Exception as e:
                    self.logger.error(f"Error processing prediction: {e}")
                    
        except Exception as e:
            self.logger.error(f"Error in event processing loop: {e}")
            
    async def _process_prediction(self, prediction_data: Dict[str, Any]):
        """Process liquidation prediction and generate alpha signals"""
        try:
            # Convert to LiquidationPrediction
            prediction = self._dict_to_liquidation_prediction(prediction_data)
            
            # Check if signal should be generated
            if await self._should_generate_signal(prediction):
                # Generate alpha signals
                signals = await self._generate_alpha_signals(prediction)
                
                # Publish signals
                for signal in signals:
                    await self._publish_alpha_signal(signal)
                    
        except Exception as e:
            self.logger.error(f"Error processing prediction: {e}")
            
    async def _should_generate_signal(self, prediction: LiquidationPrediction) -> bool:
        """Check if signal should be generated based on prediction"""
        try:
            # Check deduplication
            signal_key = f"{prediction.user_address}:{prediction.protocol}"
            current_time = datetime.utcnow()
            
            if signal_key in self.recent_signals:
                last_signal_time = self.recent_signals[signal_key]
                if (current_time - last_signal_time).total_seconds() < self.deduplication_window:
                    return False
                    
            # Check thresholds
            if prediction.probability >= self.critical_threshold:
                return True
            elif prediction.probability >= self.high_threshold:
                return True
            elif prediction.probability >= self.medium_threshold:
                return True
                
            return False
            
        except Exception as e:
            self.logger.error(f"Error checking signal generation: {e}")
            return False
            
    async def _generate_alpha_signals(self, prediction: LiquidationPrediction) -> List[AlphaSignal]:
        """Generate alpha signals from liquidation prediction"""
        signals = []
        
        try:
            # Update deduplication tracking
            signal_key = f"{prediction.user_address}:{prediction.protocol}"
            self.recent_signals[signal_key] = datetime.utcnow()
            
            # Generate liquidation alert signal
            liquidation_signal = await self._generate_liquidation_alert_signal(prediction)
            if liquidation_signal:
                signals.append(liquidation_signal)
                
            # Generate arbitrage opportunity signal
            arbitrage_signal = await self._generate_arbitrage_signal(prediction)
            if arbitrage_signal:
                signals.append(arbitrage_signal)
                
            # Generate risk mitigation signal
            risk_signal = await self._generate_risk_mitigation_signal(prediction)
            if risk_signal:
                signals.append(risk_signal)
                
        except Exception as e:
            self.logger.error(f"Error generating alpha signals: {e}")
            
        return signals
        
    async def _generate_liquidation_alert_signal(self, prediction: LiquidationPrediction) -> Optional[AlphaSignal]:
        """Generate liquidation alert signal"""
        try:
            # Determine risk level
            risk_level = self._determine_risk_level(prediction.probability)
            
            # Determine action based on probability
            if prediction.probability >= self.critical_threshold:
                action = "IMMEDIATE_LIQUIDATION_WATCH"
            elif prediction.probability >= self.high_threshold:
                action = "HIGH_RISK_MONITORING"
            else:
                action = "MEDIUM_RISK_MONITORING"
                
            # Calculate expected value
            expected_value = prediction.value_at_risk_usd
            
            signal = AlphaSignal(
                signal_id=f"liquidation_{prediction.user_address}_{prediction.protocol}_{int(datetime.utcnow().timestamp())}",
                signal_type=SignalType.LIQUIDATION_ALERT,
                protocol=prediction.protocol,
                user_address=prediction.user_address,
                asset_pair=f"{prediction.protocol}_LIQUIDATION",
                action=action,
                confidence=prediction.confidence_score,
                expected_value=expected_value,
                risk_level=risk_level,
                timestamp=datetime.utcnow(),
                metadata={
                    "probability": prediction.probability,
                    "time_to_liquidation": prediction.time_to_liquidation_minutes,
                    "contributing_factors": prediction.contributing_factors,
                    "model_version": prediction.model_version
                }
            )
            
            return signal
            
        except Exception as e:
            self.logger.error(f"Error generating liquidation alert signal: {e}")
            return None
            
    async def _generate_arbitrage_signal(self, prediction: LiquidationPrediction) -> Optional[AlphaSignal]:
        """Generate arbitrage opportunity signal"""
        try:
            # Only generate arbitrage signals for high probability liquidations
            if prediction.probability < self.high_threshold:
                return None
                
            # Calculate arbitrage opportunity
            arbitrage_value = await self._calculate_arbitrage_value(prediction)
            
            if arbitrage_value <= 0:
                return None
                
            signal = AlphaSignal(
                signal_id=f"arbitrage_{prediction.user_address}_{prediction.protocol}_{int(datetime.utcnow().timestamp())}",
                signal_type=SignalType.ARBITRAGE,
                protocol=prediction.protocol,
                user_address=prediction.user_address,
                asset_pair=f"{prediction.protocol}_ARBITRAGE",
                action="EXECUTE_LIQUIDATION_ARBITRAGE",
                confidence=prediction.confidence_score * 0.8,  # Slightly lower confidence for arbitrage
                expected_value=arbitrage_value,
                risk_level=RiskLevel.HIGH,  # Arbitrage is inherently risky
                timestamp=datetime.utcnow(),
                metadata={
                    "liquidation_probability": prediction.probability,
                    "arbitrage_type": "liquidation_arbitrage",
                    "estimated_profit": str(arbitrage_value),
                    "time_window": prediction.time_to_liquidation_minutes
                }
            )
            
            return signal
            
        except Exception as e:
            self.logger.error(f"Error generating arbitrage signal: {e}")
            return None
            
    async def _generate_risk_mitigation_signal(self, prediction: LiquidationPrediction) -> Optional[AlphaSignal]:
        """Generate risk mitigation signal"""
        try:
            # Generate risk mitigation signals for medium to high risk
            if prediction.probability < self.medium_threshold:
                return None
                
            # Determine mitigation action
            if prediction.probability >= self.critical_threshold:
                action = "HEDGE_POSITION_IMMEDIATELY"
            elif prediction.probability >= self.high_threshold:
                action = "REDUCE_EXPOSURE"
            else:
                action = "MONITOR_CLOSELY"
                
            signal = AlphaSignal(
                signal_id=f"risk_{prediction.user_address}_{prediction.protocol}_{int(datetime.utcnow().timestamp())}",
                signal_type=SignalType.RISK_MITIGATION,
                protocol=prediction.protocol,
                user_address=prediction.user_address,
                asset_pair=f"{prediction.protocol}_RISK",
                action=action,
                confidence=prediction.confidence_score * 0.9,
                expected_value=None,  # Risk mitigation doesn't have direct value
                risk_level=self._determine_risk_level(prediction.probability),
                timestamp=datetime.utcnow(),
                metadata={
                    "liquidation_probability": prediction.probability,
                    "mitigation_strategy": action,
                    "risk_factors": prediction.contributing_factors,
                    "recommended_actions": self._get_mitigation_recommendations(prediction)
                }
            )
            
            return signal
            
        except Exception as e:
            self.logger.error(f"Error generating risk mitigation signal: {e}")
            return None
            
    def _determine_risk_level(self, probability: float) -> RiskLevel:
        """Determine risk level based on probability"""
        if probability >= self.critical_threshold:
            return RiskLevel.CRITICAL
        elif probability >= self.high_threshold:
            return RiskLevel.HIGH
        elif probability >= self.medium_threshold:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW
            
    async def _calculate_arbitrage_value(self, prediction: LiquidationPrediction) -> Decimal:
        """Calculate potential arbitrage value"""
        try:
            # Simplified arbitrage calculation for demo
            # In production, this would consider:
            # - Liquidation penalty
            # - Gas costs
            # - Slippage
            # - Market impact
            
            base_value = prediction.value_at_risk_usd
            liquidation_penalty = Decimal("0.05")  # 5% penalty
            gas_cost = Decimal("100")  # Estimated gas cost in USD
            
            # Arbitrage value = liquidation penalty - gas costs
            arbitrage_value = (base_value * liquidation_penalty) - gas_cost
            
            return max(arbitrage_value, Decimal("0"))
            
        except Exception as e:
            self.logger.error(f"Error calculating arbitrage value: {e}")
            return Decimal("0")
            
    def _get_mitigation_recommendations(self, prediction: LiquidationPrediction) -> List[str]:
        """Get risk mitigation recommendations"""
        recommendations = []
        
        try:
            if prediction.probability >= self.critical_threshold:
                recommendations.extend([
                    "Immediately reduce exposure to affected assets",
                    "Consider hedging with inverse positions",
                    "Monitor gas prices for optimal execution timing",
                    "Prepare liquidation execution strategy"
                ])
            elif prediction.probability >= self.high_threshold:
                recommendations.extend([
                    "Reduce position size gradually",
                    "Diversify collateral assets",
                    "Monitor market conditions closely",
                    "Set up automated risk alerts"
                ])
            else:
                recommendations.extend([
                    "Continue monitoring position",
                    "Review risk management parameters",
                    "Consider reducing leverage",
                    "Stay informed about market developments"
                ])
                
        except Exception as e:
            self.logger.error(f"Error getting mitigation recommendations: {e}")
            recommendations.append("Consult risk management team")
            
        return recommendations
        
    async def _publish_alpha_signal(self, signal: AlphaSignal):
        """Publish alpha signal to Kafka"""
        try:
            signal_data = {
                "signal_id": signal.signal_id,
                "signal_type": signal.signal_type.value,
                "protocol": signal.protocol,
                "user_address": signal.user_address,
                "asset_pair": signal.asset_pair,
                "action": signal.action,
                "confidence": signal.confidence,
                "expected_value": str(signal.expected_value) if signal.expected_value else None,
                "risk_level": signal.risk_level.value,
                "timestamp": signal.timestamp.isoformat(),
                "metadata": signal.metadata
            }
            
            if self.producer:
                future = self.producer.send(
                    "alpha_signals",  # Custom topic for alpha signals
                    value=signal_data,
                    key=signal.user_address
                )
                
                # Wait for the send to complete
                record_metadata = future.get(timeout=10)
                
                self.logger.info(
                    f"Published alpha signal: {signal.signal_type.value} "
                    f"for user {signal.user_address} with confidence {signal.confidence:.3f}"
                )
                
        except KafkaError as e:
            self.logger.error(f"Kafka publish error: {e}")
        except Exception as e:
            self.logger.error(f"Error publishing alpha signal: {e}")
            
    def _dict_to_liquidation_prediction(self, prediction_dict: Dict[str, Any]) -> LiquidationPrediction:
        """Convert dictionary to LiquidationPrediction"""
        return LiquidationPrediction(
            user_address=prediction_dict["user_address"],
            protocol=prediction_dict["protocol"],
            probability=prediction_dict["probability"],
            confidence_score=prediction_dict["confidence_score"],
            time_to_liquidation_minutes=prediction_dict.get("time_to_liquidation_minutes"),
            value_at_risk_usd=Decimal(prediction_dict["value_at_risk_usd"]),
            contributing_factors=prediction_dict["contributing_factors"],
            timestamp=datetime.fromisoformat(prediction_dict["timestamp"]),
            model_version=prediction_dict["model_version"]
        )
        
    def get_status(self) -> Dict[str, Any]:
        """Get service status"""
        return {
            "is_running": self.is_running,
            "kafka_consumer_ready": self.consumer is not None,
            "kafka_producer_ready": self.producer is not None,
            "critical_threshold": self.critical_threshold,
            "high_threshold": self.high_threshold,
            "medium_threshold": self.medium_threshold,
            "recent_signals_count": len(self.recent_signals)
        } 