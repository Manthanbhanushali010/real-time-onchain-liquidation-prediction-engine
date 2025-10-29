"""
ML prediction service for liquidation forecasting
"""

import json
import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from decimal import Decimal
from kafka import KafkaConsumer, KafkaProducer
from kafka.errors import KafkaError
import onnxruntime as ort
from sklearn.preprocessing import StandardScaler
import joblib

from ..config import settings, KAFKA_TOPICS
from ..models.entities import PositionState, LiquidationPrediction, PriceData


class MLPredictor:
    """Machine learning prediction service for liquidation forecasting"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.consumer: Optional[KafkaConsumer] = None
        self.producer: Optional[KafkaProducer] = None
        self.model: Optional[ort.InferenceSession] = None
        self.scaler: Optional[StandardScaler] = None
        self.is_running = False
        
        # Model metadata
        self.model_version = "1.0.0"
        self.model_features = [
            'health_factor', 'collateral_amount', 'borrowed_amount',
            'collateral_price_volatility', 'borrowed_price_volatility',
            'gas_price', 'market_volatility', 'time_since_last_update',
            'protocol_risk_score', 'asset_risk_score'
        ]
        
        # Historical data for feature engineering
        self.price_history: Dict[str, List[Tuple[datetime, Decimal]]] = {}
        self.health_factor_history: Dict[str, List[Tuple[datetime, Decimal]]] = {}
        
    async def start(self):
        """Start the ML prediction service"""
        self.logger.info("Starting ML prediction service")
        
        # Load ML model
        await self._load_model()
        
        # Initialize Kafka
        await self._init_kafka()
        
        self.is_running = True
        
        # Start processing events
        await self._process_events()
        
    async def stop(self):
        """Stop the ML prediction service"""
        self.logger.info("Stopping ML prediction service")
        self.is_running = False
        
        if self.consumer:
            self.consumer.close()
            
        if self.producer:
            self.producer.close()
            
    async def _load_model(self):
        """Load the trained ML model"""
        try:
            # Load ONNX model
            model_path = settings.model_path
            self.model = ort.InferenceSession(model_path)
            self.logger.info(f"Loaded ONNX model from {model_path}")
            
            # Load scaler
            scaler_path = model_path.replace('.onnx', '_scaler.pkl')
            self.scaler = joblib.load(scaler_path)
            self.logger.info(f"Loaded scaler from {scaler_path}")
            
        except Exception as e:
            self.logger.error(f"Failed to load model: {e}")
            # Create a simple fallback model for demo
            await self._create_fallback_model()
            
    async def _create_fallback_model(self):
        """Create a simple fallback model for demo purposes"""
        self.logger.info("Creating fallback model for demo")
        
        # Simple rule-based model
        self.model = None
        self.scaler = None
        
    async def _init_kafka(self):
        """Initialize Kafka consumer and producer"""
        try:
            # Consumer for position health updates
            self.consumer = KafkaConsumer(
                KAFKA_TOPICS["defi_positions_health"],
                bootstrap_servers=settings.kafka_bootstrap_servers,
                client_id=f"{settings.kafka_client_id}-ml-predictor",
                group_id=f"{settings.kafka_client_id}-ml-predictor-group",
                auto_offset_reset='latest',
                enable_auto_commit=True,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                key_deserializer=lambda k: k.decode('utf-8') if k else None
            )
            
            # Producer for predictions
            self.producer = KafkaProducer(
                bootstrap_servers=settings.kafka_bootstrap_servers,
                client_id=f"{settings.kafka_client_id}-ml-predictor-producer",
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
        """Process incoming position updates"""
        try:
            for message in self.consumer:
                if not self.is_running:
                    break
                    
                try:
                    position_data = message.value
                    await self._process_position_update(position_data)
                    
                except Exception as e:
                    self.logger.error(f"Error processing position update: {e}")
                    
        except Exception as e:
            self.logger.error(f"Error in event processing loop: {e}")
            
    async def _process_position_update(self, position_data: Dict[str, Any]):
        """Process position update and generate prediction"""
        try:
            # Convert to PositionState
            position = self._dict_to_position_state(position_data)
            
            # Skip if position is not active
            if not position.is_active:
                return
                
            # Generate prediction
            prediction = await self._generate_prediction(position)
            if prediction:
                await self._publish_prediction(prediction)
                
        except Exception as e:
            self.logger.error(f"Error processing position update: {e}")
            
    async def _generate_prediction(self, position: PositionState) -> Optional[LiquidationPrediction]:
        """Generate liquidation prediction for position"""
        try:
            # Extract features
            features = await self._extract_features(position)
            
            # Make prediction
            if self.model and self.scaler:
                # Use trained model
                probability, confidence = await self._predict_with_model(features)
            else:
                # Use fallback model
                probability, confidence = await self._predict_with_fallback(position, features)
                
            # Calculate additional metrics
            time_to_liquidation = await self._estimate_time_to_liquidation(position, probability)
            value_at_risk = await self._calculate_value_at_risk(position)
            contributing_factors = await self._identify_contributing_factors(position, features)
            
            # Create prediction object
            prediction = LiquidationPrediction(
                user_address=position.user_address,
                protocol=position.protocol,
                probability=probability,
                confidence_score=confidence,
                time_to_liquidation_minutes=time_to_liquidation,
                value_at_risk_usd=value_at_risk,
                contributing_factors=contributing_factors,
                timestamp=datetime.utcnow(),
                model_version=self.model_version
            )
            
            return prediction
            
        except Exception as e:
            self.logger.error(f"Error generating prediction: {e}")
            return None
            
    async def _extract_features(self, position: PositionState) -> Dict[str, float]:
        """Extract features for ML model"""
        try:
            features = {}
            
            # Basic position features
            features['health_factor'] = float(position.health_factor)
            features['collateral_amount'] = float(position.collateral_amount)
            features['borrowed_amount'] = float(position.borrowed_amount)
            
            # Price volatility features
            features['collateral_price_volatility'] = await self._calculate_price_volatility(
                position.collateral_asset, hours=24
            )
            features['borrowed_price_volatility'] = await self._calculate_price_volatility(
                position.borrowed_asset, hours=24
            )
            
            # Market features
            features['gas_price'] = await self._get_gas_price()
            features['market_volatility'] = await self._get_market_volatility()
            
            # Time features
            features['time_since_last_update'] = (
                datetime.utcnow() - position.last_updated
            ).total_seconds() / 3600  # hours
            
            # Protocol and asset risk scores
            features['protocol_risk_score'] = await self._get_protocol_risk_score(position.protocol)
            features['asset_risk_score'] = await self._get_asset_risk_score(position.collateral_asset)
            
            return features
            
        except Exception as e:
            self.logger.error(f"Error extracting features: {e}")
            return {}
            
    async def _predict_with_model(self, features: Dict[str, float]) -> Tuple[float, float]:
        """Make prediction using trained model"""
        try:
            # Prepare feature vector
            feature_vector = []
            for feature_name in self.model_features:
                feature_vector.append(features.get(feature_name, 0.0))
                
            # Scale features
            feature_array = np.array(feature_vector).reshape(1, -1)
            scaled_features = self.scaler.transform(feature_array)
            
            # Make prediction
            input_name = self.model.get_inputs()[0].name
            output_name = self.model.get_outputs()[0].name
            
            prediction = self.model.run([output_name], {input_name: scaled_features.astype(np.float32)})
            
            probability = float(prediction[0][0])
            confidence = float(prediction[0][1]) if prediction[0].shape[0] > 1 else 0.8
            
            return probability, confidence
            
        except Exception as e:
            self.logger.error(f"Error making model prediction: {e}")
            return 0.0, 0.0
            
    async def _predict_with_fallback(self, position: PositionState, features: Dict[str, float]) -> Tuple[float, float]:
        """Make prediction using fallback rule-based model"""
        try:
            health_factor = features.get('health_factor', 1.0)
            collateral_volatility = features.get('collateral_price_volatility', 0.0)
            borrowed_volatility = features.get('borrowed_price_volatility', 0.0)
            market_volatility = features.get('market_volatility', 0.0)
            
            # Simple rule-based probability calculation
            base_probability = 0.0
            
            # Health factor contribution
            if health_factor < 1.1:
                base_probability += 0.8
            elif health_factor < 1.3:
                base_probability += 0.4
            elif health_factor < 1.5:
                base_probability += 0.2
            elif health_factor < 2.0:
                base_probability += 0.1
                
            # Volatility contribution
            volatility_contribution = (collateral_volatility + borrowed_volatility + market_volatility) * 0.1
            base_probability += min(volatility_contribution, 0.3)
            
            # Protocol risk contribution
            protocol_risk = features.get('protocol_risk_score', 0.5)
            base_probability += protocol_risk * 0.2
            
            # Cap probability at 0.95
            probability = min(base_probability, 0.95)
            
            # Confidence based on data quality
            confidence = 0.7  # Base confidence for fallback model
            
            return probability, confidence
            
        except Exception as e:
            self.logger.error(f"Error making fallback prediction: {e}")
            return 0.0, 0.0
            
    async def _estimate_time_to_liquidation(self, position: PositionState, probability: float) -> Optional[int]:
        """Estimate time to liquidation in minutes"""
        try:
            if probability < 0.1:
                return None  # No immediate risk
                
            health_factor = float(position.health_factor)
            
            # Simple estimation based on health factor and probability
            if health_factor < 1.05:
                return 30  # Very high risk - 30 minutes
            elif health_factor < 1.1:
                return 120  # High risk - 2 hours
            elif health_factor < 1.2:
                return 480  # Medium risk - 8 hours
            elif health_factor < 1.3:
                return 1440  # Low risk - 24 hours
            else:
                return None  # Safe
                
        except Exception as e:
            self.logger.error(f"Error estimating time to liquidation: {e}")
            return None
            
    async def _calculate_value_at_risk(self, position: PositionState) -> Decimal:
        """Calculate value at risk in USD"""
        try:
            # Simplified calculation for demo
            # In production, this would use real price feeds
            collateral_price = await self._get_asset_price(position.collateral_asset)
            borrowed_price = await self._get_asset_price(position.borrowed_asset)
            
            collateral_value = position.collateral_amount * collateral_price
            borrowed_value = position.borrowed_amount * borrowed_price
            
            # Value at risk is the collateral value
            return collateral_value
            
        except Exception as e:
            self.logger.error(f"Error calculating value at risk: {e}")
            return Decimal("0")
            
    async def _identify_contributing_factors(self, position: PositionState, features: Dict[str, float]) -> List[str]:
        """Identify factors contributing to liquidation risk"""
        factors = []
        
        try:
            health_factor = features.get('health_factor', 1.0)
            
            if health_factor < 1.1:
                factors.append("Very low health factor")
            elif health_factor < 1.3:
                factors.append("Low health factor")
                
            collateral_volatility = features.get('collateral_price_volatility', 0.0)
            if collateral_volatility > 0.1:
                factors.append("High collateral price volatility")
                
            borrowed_volatility = features.get('borrowed_price_volatility', 0.0)
            if borrowed_volatility > 0.1:
                factors.append("High borrowed asset volatility")
                
            market_volatility = features.get('market_volatility', 0.0)
            if market_volatility > 0.15:
                factors.append("High market volatility")
                
            gas_price = features.get('gas_price', 0)
            if gas_price > 100:
                factors.append("High gas prices")
                
            protocol_risk = features.get('protocol_risk_score', 0.5)
            if protocol_risk > 0.7:
                factors.append("High protocol risk")
                
            if not factors:
                factors.append("Normal market conditions")
                
        except Exception as e:
            self.logger.error(f"Error identifying contributing factors: {e}")
            factors.append("Unable to determine factors")
            
        return factors
        
    async def _calculate_price_volatility(self, asset: str, hours: int = 24) -> float:
        """Calculate price volatility for asset"""
        try:
            # Simplified volatility calculation for demo
            # In production, this would use historical price data
            base_volatility = {
                "WETH": 0.05,
                "WBTC": 0.04,
                "LINK": 0.08,
                "UNI": 0.06,
                "AAVE": 0.07,
                "COMP": 0.06,
                "USDC": 0.001,
                "USDT": 0.001,
                "DAI": 0.001
            }
            
            return base_volatility.get(asset, 0.03)
            
        except Exception as e:
            self.logger.error(f"Error calculating price volatility: {e}")
            return 0.03
            
    async def _get_gas_price(self) -> int:
        """Get current gas price in gwei"""
        # Simplified for demo
        return 50
        
    async def _get_market_volatility(self) -> float:
        """Get current market volatility index"""
        # Simplified for demo
        return 0.05
        
    async def _get_protocol_risk_score(self, protocol: str) -> float:
        """Get protocol risk score"""
        # Simplified for demo
        risk_scores = {
            "aave_v3": 0.3,
            "compound_v3": 0.4,
            "makerdao": 0.5
        }
        return risk_scores.get(protocol, 0.5)
        
    async def _get_asset_risk_score(self, asset: str) -> float:
        """Get asset risk score"""
        # Simplified for demo
        risk_scores = {
            "WETH": 0.4,
            "WBTC": 0.3,
            "LINK": 0.6,
            "UNI": 0.5,
            "AAVE": 0.6,
            "COMP": 0.5,
            "USDC": 0.1,
            "USDT": 0.1,
            "DAI": 0.1
        }
        return risk_scores.get(asset, 0.5)
        
    async def _get_asset_price(self, asset: str) -> Decimal:
        """Get current asset price"""
        # Simplified for demo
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
        
    async def _publish_prediction(self, prediction: LiquidationPrediction):
        """Publish prediction to Kafka"""
        try:
            prediction_data = {
                "user_address": prediction.user_address,
                "protocol": prediction.protocol,
                "probability": prediction.probability,
                "confidence_score": prediction.confidence_score,
                "time_to_liquidation_minutes": prediction.time_to_liquidation_minutes,
                "value_at_risk_usd": str(prediction.value_at_risk_usd),
                "contributing_factors": prediction.contributing_factors,
                "timestamp": prediction.timestamp.isoformat(),
                "model_version": prediction.model_version
            }
            
            if self.producer:
                future = self.producer.send(
                    KAFKA_TOPICS["liquidation_alpha_signals"],
                    value=prediction_data,
                    key=prediction.user_address
                )
                
                # Wait for the send to complete
                record_metadata = future.get(timeout=10)
                
                self.logger.debug(
                    f"Published prediction for user {prediction.user_address} "
                    f"probability: {prediction.probability:.3f}"
                )
                
        except KafkaError as e:
            self.logger.error(f"Kafka publish error: {e}")
        except Exception as e:
            self.logger.error(f"Error publishing prediction: {e}")
            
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
        
    def get_status(self) -> Dict[str, Any]:
        """Get service status"""
        return {
            "is_running": self.is_running,
            "kafka_consumer_ready": self.consumer is not None,
            "kafka_producer_ready": self.producer is not None,
            "model_loaded": self.model is not None,
            "scaler_loaded": self.scaler is not None,
            "model_version": self.model_version,
            "features_count": len(self.model_features)
        } 