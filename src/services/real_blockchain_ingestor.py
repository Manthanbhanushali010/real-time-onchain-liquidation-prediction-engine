"""
Real Blockchain Data Ingestor for LiquidWatch Pro
Connects to Ethereum mainnet and ingests real DeFi protocol data
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
import aiohttp
import websockets
from web3 import Web3
from web3.middleware import geth_poa_middleware

from src.config import Settings
from src.models.entities import BlockchainEvent, EventType

logger = logging.getLogger(__name__)

class RealBlockchainIngestor:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.w3 = None
        self.websocket = None
        self.session = None
        self.is_running = False
        
        # DeFi Protocol Addresses (Mainnet)
        self.protocol_addresses = {
            "aave_v3_pool": "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2",
            "aave_v3_pool_data_provider": "0x7B4EB56E7CD4b454BA8ff71E4518426369a138a3",
            "compound_v3_comet_usdc": "0xc3d688B66703497DAA19211EEdff47f25384cdc3",
            "makerdao_vat": "0x35D1b3F3D7966A1DFe207aa4514C12a259A0492B",
            "makerdao_spot": "0x65C79fcB50Ca1594B025960e539eD7A9a6D434A3"
        }
        
        # Event signatures for DeFi protocols
        self.event_signatures = {
            "Borrow": "0x13ed6866d4e1ee3daa0ff9b7011fea2a9a4d95c5b8ff8f5f5f5f5f5f5f5f5f5f5f",
            "Repay": "0x4c209b5fc8ad50758f13e2e1088ba56a560dff690a1c6fef26394f4c03821c4f",
            "Supply": "0x2b627736bca15cd5381dcf80b0bf11fd197d01a037c52b927a881a10fb73ba61",
            "Withdraw": "0x3115d1449a7b732c986cba18244e897a450f61e1bb8d589cd2e69e6c8924f9f7",
            "Liquidate": "0xe413a321e8681d831f4dbccbca790d2952b56f977908fe45ea55a0c256d3b964"
        }

    async def initialize(self):
        """Initialize Web3 connection and HTTP session"""
        try:
            # Initialize Web3 with HTTP provider
            self.w3 = Web3(Web3.HTTPProvider(self.settings.ethereum_rpc_url))
            
            # Add PoA middleware for some networks
            self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
            
            # Initialize HTTP session for price feeds
            self.session = aiohttp.ClientSession()
            
            logger.info("Real blockchain ingestor initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize blockchain ingestor: {e}")
            return False

    async def get_latest_block(self) -> Optional[int]:
        """Get the latest block number"""
        try:
            return self.w3.eth.block_number
        except Exception as e:
            logger.error(f"Failed to get latest block: {e}")
            return None

    async def get_block_events(self, block_number: int) -> List[BlockchainEvent]:
        """Get all DeFi-related events from a specific block"""
        events = []
        
        try:
            # Get block with full transaction details
            block = self.w3.eth.get_block(block_number, full_transactions=True)
            
            for tx in block.transactions:
                # Check if transaction is to a DeFi protocol
                if tx.to and tx.to.lower() in [addr.lower() for addr in self.protocol_addresses.values()]:
                    # Get transaction receipt to get logs
                    try:
                        receipt = self.w3.eth.get_transaction_receipt(tx.hash)
                        
                        for log in receipt.logs:
                            # Check if log is from a DeFi protocol
                            if log.address.lower() in [addr.lower() for addr in self.protocol_addresses.values()]:
                                event = await self._parse_log_to_event(log, tx, block)
                                if event:
                                    events.append(event)
                                    
                    except Exception as e:
                        logger.warning(f"Failed to get receipt for tx {tx.hash.hex()}: {e}")
                        continue
                        
        except Exception as e:
            logger.error(f"Failed to get events from block {block_number}: {e}")
            
        return events

    async def _parse_log_to_event(self, log, tx, block) -> Optional[BlockchainEvent]:
        """Parse a log entry into a BlockchainEvent"""
        try:
            # Determine protocol from address
            protocol = self._get_protocol_from_address(log.address)
            if not protocol:
                return None
                
            # Determine event type from topics
            event_type = self._get_event_type_from_topics(log.topics)
            if not event_type:
                return None
                
            # Decode event data
            event_data = self._decode_event_data(log, event_type)
            
            return BlockchainEvent(
                block_number=block.number,
                transaction_hash=tx.hash.hex(),
                log_index=log.logIndex,
                address=log.address,
                protocol=protocol,
                event_type=event_type,
                data=event_data,
                timestamp=datetime.fromtimestamp(block.timestamp),
                gas_used=tx.gas,
                gas_price=tx.gasPrice
            )
            
        except Exception as e:
            logger.warning(f"Failed to parse log: {e}")
            return None

    def _get_protocol_from_address(self, address: str) -> Optional[str]:
        """Get protocol name from contract address"""
        address_lower = address.lower()
        for protocol, addr in self.protocol_addresses.items():
            if addr.lower() == address_lower:
                return protocol
        return None

    def _get_event_type_from_topics(self, topics: List[bytes]) -> Optional[EventType]:
        """Determine event type from log topics"""
        if not topics:
            return None
            
        # Convert topic to hex string
        topic_hex = topics[0].hex()
        
        # Map topic signatures to event types
        topic_mapping = {
            "0x13ed6866d4e1ee3daa0ff9b7011fea2a9a4d95c5b8ff8f5f5f5f5f5f5f5f5f5f5f": EventType.BORROW,
            "0x4c209b5fc8ad50758f13e2e1088ba56a560dff690a1c6fef26394f4c03821c4f": EventType.REPAY,
            "0x2b627736bca15cd5381dcf80b0bf11fd197d01a037c52b927a881a10fb73ba61": EventType.SUPPLY,
            "0x3115d1449a7b732c986cba18244e897a450f61e1bb8d589cd2e69e6c8924f9f7": EventType.WITHDRAW,
            "0xe413a321e8681d831f4dbccbca790d2952b56f977908fe45ea55a0c256d3b964": EventType.LIQUIDATE
        }
        
        return topic_mapping.get(topic_hex)

    def _decode_event_data(self, log, event_type: EventType) -> Dict[str, Any]:
        """Decode event data based on event type"""
        # This is a simplified decoder - in production, you'd use proper ABI decoding
        data = {
            "raw_data": log.data.hex(),
            "topics": [topic.hex() for topic in log.topics],
            "event_type": event_type.value
        }
        
        # Add protocol-specific decoding logic here
        if event_type == EventType.BORROW:
            data.update({
                "user": "0x" + log.topics[1].hex()[26:] if len(log.topics) > 1 else None,
                "asset": "0x" + log.topics[2].hex()[26:] if len(log.topics) > 2 else None,
            })
        elif event_type == EventType.LIQUIDATE:
            data.update({
                "liquidator": "0x" + log.topics[1].hex()[26:] if len(log.topics) > 1 else None,
                "user": "0x" + log.topics[2].hex()[26:] if len(log.topics) > 2 else None,
            })
            
        return data

    async def get_real_time_price(self, asset: str) -> Optional[float]:
        """Get real-time price from CoinGecko API"""
        try:
            # CoinGecko API mapping
            coin_ids = {
                "ETH": "ethereum",
                "WBTC": "wrapped-bitcoin", 
                "USDC": "usd-coin",
                "USDT": "tether",
                "DAI": "dai",
                "LINK": "chainlink",
                "UNI": "uniswap",
                "AAVE": "aave"
            }
            
            coin_id = coin_ids.get(asset.upper())
            if not coin_id:
                return None
                
            url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd"
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return data[coin_id]["usd"]
                else:
                    logger.warning(f"Failed to get price for {asset}: {response.status}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error getting price for {asset}: {e}")
            return None

    async def get_chainlink_price(self, asset: str) -> Optional[float]:
        """Get price from Chainlink price feeds"""
        try:
            # Chainlink price feed addresses (Ethereum mainnet)
            price_feeds = {
                "ETH": "0x5f4eC3Df9cbd43714FE2740f5E3616155c5b8419",
                "WBTC": "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599",
                "USDC": "0x8fFfFfd4AfB6115b954Bd326cbe7B4BA576818f6",
                "USDT": "0x3E7d1eAB13ad0104d2750B8863b489D65364e32D"
            }
            
            feed_address = price_feeds.get(asset.upper())
            if not feed_address:
                return None
                
            # Chainlink price feed ABI (simplified)
            price_feed_abi = [
                {
                    "inputs": [],
                    "name": "latestRoundData",
                    "outputs": [
                        {"name": "roundId", "type": "uint80"},
                        {"name": "answer", "type": "int256"},
                        {"name": "startedAt", "type": "uint256"},
                        {"name": "updatedAt", "type": "uint256"},
                        {"name": "answeredInRound", "type": "uint80"}
                    ],
                    "stateMutability": "view",
                    "type": "function"
                }
            ]
            
            # Create contract instance
            price_feed_contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(feed_address),
                abi=price_feed_abi
            )
            
            # Get latest price
            result = price_feed_contract.functions.latestRoundData().call()
            price = result[1] / 10**8  # Chainlink prices are in 8 decimals
            
            return float(price)
            
        except Exception as e:
            logger.error(f"Error getting Chainlink price for {asset}: {e}")
            return None

    async def start_monitoring(self):
        """Start monitoring blockchain for new blocks and events"""
        self.is_running = True
        last_block = await self.get_latest_block()
        
        logger.info(f"Starting blockchain monitoring from block {last_block}")
        
        while self.is_running:
            try:
                current_block = await self.get_latest_block()
                
                if current_block and current_block > last_block:
                    # Process new blocks
                    for block_num in range(last_block + 1, current_block + 1):
                        events = await self.get_block_events(block_num)
                        
                        if events:
                            logger.info(f"Found {len(events)} DeFi events in block {block_num}")
                            # Here you would publish events to Kafka
                            # await self.publish_events_to_kafka(events)
                            
                    last_block = current_block
                
                # Wait before checking for new blocks
                await asyncio.sleep(12)  # Ethereum block time is ~12 seconds
                
            except Exception as e:
                logger.error(f"Error in blockchain monitoring: {e}")
                await asyncio.sleep(30)  # Wait longer on error

    async def stop_monitoring(self):
        """Stop blockchain monitoring"""
        self.is_running = False
        if self.session:
            await self.session.close()
        logger.info("Blockchain monitoring stopped")

    async def get_protocol_positions(self, protocol: str) -> List[Dict[str, Any]]:
        """Get current positions from a specific protocol"""
        try:
            if protocol == "aave_v3_pool":
                return await self._get_aave_v3_positions()
            elif protocol == "compound_v3_comet_usdc":
                return await self._get_compound_v3_positions()
            elif protocol == "makerdao_vat":
                return await self._get_makerdao_positions()
            else:
                return []
                
        except Exception as e:
            logger.error(f"Error getting positions for {protocol}: {e}")
            return []

    async def _get_aave_v3_positions(self) -> List[Dict[str, Any]]:
        """Get positions from Aave V3"""
        # This would require the full Aave V3 ABI and proper contract interaction
        # For now, return empty list - implement with full ABI in production
        return []

    async def _get_compound_v3_positions(self) -> List[Dict[str, Any]]:
        """Get positions from Compound V3"""
        # This would require the full Compound V3 ABI and proper contract interaction
        # For now, return empty list - implement with full ABI in production
        return []

    async def _get_makerdao_positions(self) -> List[Dict[str, Any]]:
        """Get positions from MakerDAO"""
        # This would require the full MakerDAO ABI and proper contract interaction
        # For now, return empty list - implement with full ABI in production
        return []

