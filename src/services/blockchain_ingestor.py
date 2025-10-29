"""
Blockchain data ingestion service
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Optional, Dict, Any
import websockets
from kafka import KafkaProducer
from kafka.errors import KafkaError

from ..config import settings, KAFKA_TOPICS
from ..models.entities import BlockchainEvent


class BlockchainIngestor:
    """Real-time blockchain data ingestion service"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.websocket: Optional[websockets.WebSocketServerProtocol] = None
        self.producer: Optional[KafkaProducer] = None
        self.is_running = False
        self.reconnect_delay = 1
        self.max_reconnect_delay = 60
        
    async def start(self):
        """Start the blockchain ingestion service"""
        self.logger.info("Starting blockchain ingestion service")
        
        # Initialize Kafka producer
        await self._init_kafka_producer()
        
        # Start WebSocket connection
        await self._connect_websocket()
        
        self.is_running = True
        
    async def stop(self):
        """Stop the blockchain ingestion service"""
        self.logger.info("Stopping blockchain ingestion service")
        self.is_running = False
        
        if self.websocket:
            await self.websocket.close()
            
        if self.producer:
            self.producer.close()
            
    async def _init_kafka_producer(self):
        """Initialize Kafka producer"""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=settings.kafka_bootstrap_servers,
                client_id=f"{settings.kafka_client_id}-ingestor",
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                acks='all',
                retries=3,
                max_in_flight_requests_per_connection=1,
                enable_idempotence=True
            )
            self.logger.info("Kafka producer initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize Kafka producer: {e}")
            raise
            
    async def _connect_websocket(self):
        """Connect to Ethereum WebSocket RPC"""
        ws_url = settings.ethereum_ws_url or settings.ethereum_rpc_url.replace('https://', 'wss://')
        
        while self.is_running:
            try:
                self.logger.info(f"Connecting to WebSocket: {ws_url}")
                
                async with websockets.connect(ws_url) as websocket:
                    self.websocket = websocket
                    self.logger.info("WebSocket connected successfully")
                    
                    # Subscribe to blockchain events
                    await self._subscribe_to_events()
                    
                    # Process incoming messages
                    await self._process_messages()
                    
            except websockets.exceptions.ConnectionClosed:
                self.logger.warning("WebSocket connection closed")
            except Exception as e:
                self.logger.error(f"WebSocket error: {e}")
            
            # Exponential backoff for reconnection
            if self.is_running:
                await asyncio.sleep(self.reconnect_delay)
                self.reconnect_delay = min(self.reconnect_delay * 2, self.max_reconnect_delay)
                
    async def _subscribe_to_events(self):
        """Subscribe to blockchain events"""
        subscriptions = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "eth_subscribe",
                "params": ["newHeads"]
            },
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "eth_subscribe",
                "params": ["logs", {"address": None}]
            },
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "eth_subscribe",
                "params": ["pendingTransactions"]
            }
        ]
        
        for subscription in subscriptions:
            await self.websocket.send(json.dumps(subscription))
            response = await self.websocket.recv()
            self.logger.info(f"Subscription response: {response}")
            
    async def _process_messages(self):
        """Process incoming WebSocket messages"""
        async for message in self.websocket:
            if not self.is_running:
                break
                
            try:
                data = json.loads(message)
                await self._handle_message(data)
            except json.JSONDecodeError as e:
                self.logger.error(f"Failed to parse JSON message: {e}")
            except Exception as e:
                self.logger.error(f"Error processing message: {e}")
                
    async def _handle_message(self, data: Dict[str, Any]):
        """Handle incoming WebSocket message"""
        try:
            if "method" in data and data["method"] == "eth_subscription":
                await self._handle_subscription(data)
            elif "result" in data:
                await self._handle_result(data)
            else:
                self.logger.debug(f"Unhandled message type: {data}")
                
        except Exception as e:
            self.logger.error(f"Error handling message: {e}")
            
    async def _handle_subscription(self, data: Dict[str, Any]):
        """Handle subscription notification"""
        subscription_type = data.get("params", {}).get("subscription")
        
        if subscription_type == "newHeads":
            await self._handle_new_block(data["params"]["result"])
        elif subscription_type == "logs":
            await self._handle_new_log(data["params"]["result"])
        elif subscription_type == "pendingTransactions":
            await self._handle_pending_transaction(data["params"]["result"])
            
    async def _handle_new_block(self, block_data: Dict[str, Any]):
        """Handle new block event"""
        event = {
            "type": "new_block",
            "block_number": int(block_data["number"], 16),
            "block_hash": block_data["hash"],
            "timestamp": datetime.utcnow().isoformat(),
            "data": block_data
        }
        
        await self._publish_to_kafka("raw_blockchain_data", event, str(event["block_number"]))
        
    async def _handle_new_log(self, log_data: Dict[str, Any]):
        """Handle new log event"""
        event = {
            "type": "new_log",
            "block_number": int(log_data["blockNumber"], 16),
            "transaction_hash": log_data["transactionHash"],
            "log_index": int(log_data["logIndex"], 16),
            "contract_address": log_data["address"],
            "topics": log_data["topics"],
            "data": log_data["data"],
            "timestamp": datetime.utcnow().isoformat(),
            "data": log_data
        }
        
        await self._publish_to_kafka("raw_blockchain_data", event, event["transaction_hash"])
        
    async def _handle_pending_transaction(self, tx_hash: str):
        """Handle pending transaction event"""
        event = {
            "type": "pending_transaction",
            "transaction_hash": tx_hash,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await self._publish_to_kafka("raw_blockchain_data", event, tx_hash)
        
    async def _handle_result(self, data: Dict[str, Any]):
        """Handle RPC result"""
        self.logger.debug(f"Received RPC result: {data}")
        
    async def _publish_to_kafka(self, topic: str, event: Dict[str, Any], key: str):
        """Publish event to Kafka topic"""
        try:
            if self.producer:
                future = self.producer.send(
                    KAFKA_TOPICS[topic],
                    value=event,
                    key=key
                )
                
                # Wait for the send to complete
                record_metadata = await asyncio.get_event_loop().run_in_executor(
                    None, future.get, timeout=10
                )
                
                self.logger.debug(
                    f"Published to {topic}: partition={record_metadata.partition}, "
                    f"offset={record_metadata.offset}"
                )
                
        except KafkaError as e:
            self.logger.error(f"Kafka publish error: {e}")
        except Exception as e:
            self.logger.error(f"Error publishing to Kafka: {e}")
            
    async def get_latest_block(self) -> Optional[int]:
        """Get the latest block number"""
        try:
            if not self.websocket:
                return None
                
            request = {
                "jsonrpc": "2.0",
                "id": 999,
                "method": "eth_blockNumber",
                "params": []
            }
            
            await self.websocket.send(json.dumps(request))
            response = await self.websocket.recv()
            data = json.loads(response)
            
            if "result" in data:
                return int(data["result"], 16)
                
        except Exception as e:
            self.logger.error(f"Error getting latest block: {e}")
            
        return None
        
    def get_status(self) -> Dict[str, Any]:
        """Get service status"""
        return {
            "is_running": self.is_running,
            "websocket_connected": self.websocket is not None and not self.websocket.closed,
            "kafka_producer_ready": self.producer is not None,
            "reconnect_delay": self.reconnect_delay
        } 