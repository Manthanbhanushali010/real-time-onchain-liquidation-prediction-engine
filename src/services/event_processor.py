"""
DeFi event processing service
"""

import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from decimal import Decimal
from web3 import Web3
from kafka import KafkaConsumer, KafkaProducer
from kafka.errors import KafkaError

from ..config import settings, KAFKA_TOPICS, PROTOCOL_CONFIGS
from ..models.entities import DecodedEvent, EventType, BlockchainEvent


class EventProcessor:
    """DeFi event processing and decoding service"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.consumer: Optional[KafkaConsumer] = None
        self.producer: Optional[KafkaProducer] = None
        self.web3: Optional[Web3] = None
        self.is_running = False
        
        # Protocol ABIs (simplified for demo)
        self.protocol_abis = self._load_protocol_abis()
        
    def _load_protocol_abis(self) -> Dict[str, Dict[str, Any]]:
        """Load protocol ABIs"""
        return {
            "aave_v3": {
                "address": PROTOCOL_CONFIGS["aave_v3"]["address"],
                "events": {
                    "Borrow": {
                        "signature": "0x1e77e5aa874a9b1e9b0e81fd8711b65c1fc83a5bb04c21527eec2b659ed7367c",
                        "abi": [{"type": "event", "name": "Borrow", "inputs": [
                            {"type": "address", "name": "user", "indexed": True},
                            {"type": "address", "name": "asset", "indexed": True},
                            {"type": "uint256", "name": "amount"},
                            {"type": "uint256", "name": "interestRateMode"},
                            {"type": "uint256", "name": "borrowRate"},
                            {"type": "uint16", "name": "referralCode"},
                            {"type": "address", "name": "onBehalfOf", "indexed": True}
                        ]}]
                    },
                    "Repay": {
                        "signature": "0x1a2a22cb034d26d1854bdc6666a5b91fe25efbbb5dcad3b0355478d6f5c362a1",
                        "abi": [{"type": "event", "name": "Repay", "inputs": [
                            {"type": "address", "name": "user", "indexed": True},
                            {"type": "address", "name": "asset", "indexed": True},
                            {"type": "uint256", "name": "amount"},
                            {"type": "uint256", "name": "interestRateMode"},
                            {"type": "address", "name": "onBehalfOf", "indexed": True}
                        ]}]
                    },
                    "Supply": {
                        "signature": "0x2b627736bca15cd5381dcf80b0bf11fd197d01a037c52b927a881a10fb73ba61",
                        "abi": [{"type": "event", "name": "Supply", "inputs": [
                            {"type": "address", "name": "user", "indexed": True},
                            {"type": "address", "name": "asset", "indexed": True},
                            {"type": "uint256", "name": "amount"},
                            {"type": "uint16", "name": "referralCode"}
                        ]}]
                    },
                    "Withdraw": {
                        "signature": "0x3115d1449a7b732c986cba18244e897a450f61e1bb8d589cd2e69e6c8924f9f7",
                        "abi": [{"type": "event", "name": "Withdraw", "inputs": [
                            {"type": "address", "name": "user", "indexed": True},
                            {"type": "address", "name": "asset", "indexed": True},
                            {"type": "uint256", "name": "amount"},
                            {"type": "address", "name": "to", "indexed": True}
                        ]}]
                    },
                    "LiquidationCall": {
                        "signature": "0x298637f684da70674f25ae7abe9354b828d1747f0cb835ae13a86b829cbd64b3",
                        "abi": [{"type": "event", "name": "LiquidationCall", "inputs": [
                            {"type": "address", "name": "collateralAsset", "indexed": True},
                            {"type": "address", "name": "debtAsset", "indexed": True},
                            {"type": "address", "name": "user", "indexed": True},
                            {"type": "uint256", "name": "debtToCover"},
                            {"type": "uint256", "name": "liquidatedCollateralAmount"},
                            {"type": "address", "name": "liquidator"},
                            {"type": "bool", "name": "receiveAToken"}
                        ]}]
                    }
                }
            },
            "compound_v3": {
                "address": PROTOCOL_CONFIGS["compound_v3"]["address"],
                "events": {
                    "Borrow": {
                        "signature": "0x13ed6866d4e1ee3daa0ffdd91d61cbb8d8b1f3d5f6752e6faa38575add8a7f41",
                        "abi": [{"type": "event", "name": "Borrow", "inputs": [
                            {"type": "address", "name": "borrower", "indexed": True},
                            {"type": "uint256", "name": "borrowAmount"},
                            {"type": "uint256", "name": "accountBorrows"},
                            {"type": "uint256", "name": "totalBorrows"}
                        ]}]
                    },
                    "RepayBorrow": {
                        "signature": "0x1a2a22cb034d26d1854bdc6666a5b91fe25efbbb5dcad3b0355478d6f5c362a1",
                        "abi": [{"type": "event", "name": "RepayBorrow", "inputs": [
                            {"type": "address", "name": "payer", "indexed": True},
                            {"type": "address", "name": "borrower", "indexed": True},
                            {"type": "uint256", "name": "repayAmount"},
                            {"type": "uint256", "name": "accountBorrows"},
                            {"type": "uint256", "name": "totalBorrows"}
                        ]}]
                    }
                }
            }
        }
        
    async def start(self):
        """Start the event processing service"""
        self.logger.info("Starting DeFi event processing service")
        
        # Initialize Web3
        self.web3 = Web3(Web3.HTTPProvider(settings.ethereum_http_url))
        
        # Initialize Kafka consumer and producer
        await self._init_kafka()
        
        self.is_running = True
        
        # Start processing events
        await self._process_events()
        
    async def stop(self):
        """Stop the event processing service"""
        self.logger.info("Stopping DeFi event processing service")
        self.is_running = False
        
        if self.consumer:
            self.consumer.close()
            
        if self.producer:
            self.producer.close()
            
    async def _init_kafka(self):
        """Initialize Kafka consumer and producer"""
        try:
            # Consumer for raw blockchain data
            self.consumer = KafkaConsumer(
                KAFKA_TOPICS["raw_blockchain_data"],
                bootstrap_servers=settings.kafka_bootstrap_servers,
                client_id=f"{settings.kafka_client_id}-event-processor",
                group_id=f"{settings.kafka_client_id}-event-processor-group",
                auto_offset_reset='latest',
                enable_auto_commit=True,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                key_deserializer=lambda k: k.decode('utf-8') if k else None
            )
            
            # Producer for standardized events
            self.producer = KafkaProducer(
                bootstrap_servers=settings.kafka_bootstrap_servers,
                client_id=f"{settings.kafka_client_id}-event-processor-producer",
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
        """Process incoming blockchain events"""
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
        """Process a single blockchain event"""
        try:
            event_type = event_data.get("type")
            
            if event_type == "new_log":
                await self._process_log_event(event_data)
            elif event_type == "new_block":
                await self._process_block_event(event_data)
            elif event_type == "pending_transaction":
                await self._process_pending_transaction(event_data)
            else:
                self.logger.debug(f"Unhandled event type: {event_type}")
                
        except Exception as e:
            self.logger.error(f"Error processing event: {e}")
            
    async def _process_log_event(self, event_data: Dict[str, Any]):
        """Process log event and decode DeFi events"""
        try:
            contract_address = event_data.get("contract_address", "").lower()
            topics = event_data.get("topics", [])
            
            if not topics:
                return
                
            # Check if this is a DeFi protocol event
            protocol = self._identify_protocol(contract_address)
            if not protocol:
                return
                
            # Decode the event
            decoded_event = await self._decode_event(protocol, event_data)
            if decoded_event:
                await self._publish_decoded_event(decoded_event)
                
        except Exception as e:
            self.logger.error(f"Error processing log event: {e}")
            
    def _identify_protocol(self, contract_address: str) -> Optional[str]:
        """Identify DeFi protocol from contract address"""
        for protocol, config in self.protocol_abis.items():
            if config["address"].lower() == contract_address:
                return protocol
        return None
        
    async def _decode_event(self, protocol: str, event_data: Dict[str, Any]) -> Optional[DecodedEvent]:
        """Decode DeFi event from log data"""
        try:
            topics = event_data.get("topics", [])
            data = event_data.get("data", "")
            contract_address = event_data.get("contract_address", "")
            
            if not topics or not data:
                return None
                
            # Get event signature (first topic)
            event_signature = topics[0]
            
            # Find matching event
            event_name, event_config = self._find_event_by_signature(protocol, event_signature)
            if not event_name:
                return None
                
            # Decode event data
            decoded_data = self._decode_event_data(event_config["abi"][0], topics, data)
            if not decoded_data:
                return None
                
            # Create standardized event
            decoded_event = DecodedEvent(
                event_type=self._map_event_type(event_name),
                protocol=protocol,
                user_address=decoded_data.get("user", decoded_data.get("borrower", "")),
                asset=decoded_data.get("asset", ""),
                amount=Decimal(str(decoded_data.get("amount", 0))),
                block_number=event_data.get("block_number", 0),
                transaction_hash=event_data.get("transaction_hash", ""),
                timestamp=datetime.fromisoformat(event_data.get("timestamp", datetime.utcnow().isoformat())),
                log_index=event_data.get("log_index", 0),
                additional_data=decoded_data
            )
            
            return decoded_event
            
        except Exception as e:
            self.logger.error(f"Error decoding event: {e}")
            return None
            
    def _find_event_by_signature(self, protocol: str, event_signature: str) -> tuple:
        """Find event by signature"""
        protocol_events = self.protocol_abis.get(protocol, {}).get("events", {})
        
        for event_name, event_config in protocol_events.items():
            if event_config["signature"] == event_signature:
                return event_name, event_config
                
        return None, None
        
    def _decode_event_data(self, event_abi: Dict[str, Any], topics: List[str], data: str) -> Optional[Dict[str, Any]]:
        """Decode event data using Web3"""
        try:
            # Create contract event
            contract_event = self.web3.eth.contract(abi=[event_abi]).events[event_abi["name"]]
            
            # Decode log
            decoded_log = contract_event.process_log({
                "topics": topics,
                "data": data
            })
            
            return dict(decoded_log["args"])
            
        except Exception as e:
            self.logger.error(f"Error decoding event data: {e}")
            return None
            
    def _map_event_type(self, event_name: str) -> EventType:
        """Map event name to EventType enum"""
        event_mapping = {
            "Borrow": EventType.BORROW,
            "Repay": EventType.REPAY,
            "RepayBorrow": EventType.REPAY,
            "Supply": EventType.SUPPLY,
            "Withdraw": EventType.WITHDRAW,
            "LiquidationCall": EventType.LIQUIDATE,
            "Transfer": EventType.TRANSFER
        }
        
        return event_mapping.get(event_name, EventType.TRANSFER)
        
    async def _process_block_event(self, event_data: Dict[str, Any]):
        """Process new block event"""
        # For now, just log block events
        self.logger.debug(f"New block: {event_data.get('block_number')}")
        
    async def _process_pending_transaction(self, event_data: Dict[str, Any]):
        """Process pending transaction event"""
        # For now, just log pending transactions
        self.logger.debug(f"Pending transaction: {event_data.get('transaction_hash')}")
        
    async def _publish_decoded_event(self, decoded_event: DecodedEvent):
        """Publish decoded event to Kafka"""
        try:
            event_data = {
                "event_type": decoded_event.event_type.value,
                "protocol": decoded_event.protocol,
                "user_address": decoded_event.user_address,
                "asset": decoded_event.asset,
                "amount": str(decoded_event.amount),
                "block_number": decoded_event.block_number,
                "transaction_hash": decoded_event.transaction_hash,
                "timestamp": decoded_event.timestamp.isoformat(),
                "log_index": decoded_event.log_index,
                "additional_data": decoded_event.additional_data
            }
            
            if self.producer:
                future = self.producer.send(
                    KAFKA_TOPICS["standardized_defi_events"],
                    value=event_data,
                    key=decoded_event.user_address
                )
                
                # Wait for the send to complete
                record_metadata = future.get(timeout=10)
                
                self.logger.debug(
                    f"Published decoded event: {decoded_event.event_type.value} "
                    f"for user {decoded_event.user_address}"
                )
                
        except KafkaError as e:
            self.logger.error(f"Kafka publish error: {e}")
        except Exception as e:
            self.logger.error(f"Error publishing decoded event: {e}")
            
    def get_status(self) -> Dict[str, Any]:
        """Get service status"""
        return {
            "is_running": self.is_running,
            "kafka_consumer_ready": self.consumer is not None,
            "kafka_producer_ready": self.producer is not None,
            "web3_connected": self.web3 is not None and self.web3.is_connected(),
            "protocols_supported": list(self.protocol_abis.keys())
        } 