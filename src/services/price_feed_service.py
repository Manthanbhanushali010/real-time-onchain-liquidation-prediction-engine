"""
Real-Time Price Feed Service for LiquidWatch Pro
Aggregates prices from multiple sources: CoinGecko, Chainlink, Uniswap
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import aiohttp
from web3 import Web3

from src.config import Settings

logger = logging.getLogger(__name__)

class PriceFeedService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.session = None
        self.w3 = None
        self.prices = {}
        self.price_history = {}
        self.volatility_cache = {}
        
        # Supported assets
        self.supported_assets = [
            "ETH", "WBTC", "USDC", "USDT", "DAI", "LINK", "UNI", "AAVE", 
            "CRV", "MKR", "SNX", "YFI", "COMP", "BAL", "LDO"
        ]
        
        # CoinGecko API mapping
        self.coingecko_mapping = {
            "ETH": "ethereum",
            "WBTC": "wrapped-bitcoin",
            "USDC": "usd-coin", 
            "USDT": "tether",
            "DAI": "dai",
            "LINK": "chainlink",
            "UNI": "uniswap",
            "AAVE": "aave",
            "CRV": "curve-dao-token",
            "MKR": "maker",
            "SNX": "havven",
            "YFI": "yearn-finance",
            "COMP": "compound-governance-token",
            "BAL": "balancer",
            "LDO": "lido-dao"
        }
        
        # Chainlink price feed addresses (Ethereum mainnet)
        self.chainlink_feeds = {
            "ETH": "0x5f4eC3Df9cbd43714FE2740f5E3616155c5b8419",
            "WBTC": "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599",
            "USDC": "0x8fFfFfd4AfB6115b954Bd326cbe7B4BA576818f6",
            "USDT": "0x3E7d1eAB13ad0104d2750B8863b489D65364e32D",
            "LINK": "0x2c1d072e956AFFC0D435Cb7AC38EF18d24d9127c"
        }

    async def initialize(self):
        """Initialize the price feed service"""
        try:
            self.session = aiohttp.ClientSession()
            
            # Initialize Web3 for Chainlink feeds
            if self.settings.ethereum_rpc_url:
                self.w3 = Web3(Web3.HTTPProvider(self.settings.ethereum_rpc_url))
                
            logger.info("Price feed service initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize price feed service: {e}")
            return False

    async def get_price(self, asset: str, source: str = "coingecko") -> Optional[float]:
        """Get current price for an asset from specified source"""
        try:
            if source == "coingecko":
                return await self._get_coingecko_price(asset)
            elif source == "chainlink":
                return await self._get_chainlink_price(asset)
            elif source == "uniswap":
                return await self._get_uniswap_price(asset)
            else:
                logger.warning(f"Unknown price source: {source}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting price for {asset} from {source}: {e}")
            return None

    async def get_all_prices(self) -> Dict[str, float]:
        """Get prices for all supported assets from multiple sources"""
        prices = {}
        
        # Get prices from CoinGecko (primary source)
        coingecko_prices = await self._get_coingecko_prices()
        prices.update(coingecko_prices)
        
        # Get Chainlink prices for supported assets
        for asset in self.chainlink_feeds.keys():
            if asset not in prices:  # Only if not available from CoinGecko
                chainlink_price = await self._get_chainlink_price(asset)
                if chainlink_price:
                    prices[asset] = chainlink_price
                    
        # Cache the prices
        self.prices = prices
        
        # Update price history
        await self._update_price_history(prices)
        
        return prices

    async def _get_coingecko_price(self, asset: str) -> Optional[float]:
        """Get price from CoinGecko API"""
        try:
            coin_id = self.coingecko_mapping.get(asset.upper())
            if not coin_id:
                return None
                
            url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd"
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return data[coin_id]["usd"]
                else:
                    logger.warning(f"CoinGecko API error for {asset}: {response.status}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error getting CoinGecko price for {asset}: {e}")
            return None

    async def _get_coingecko_prices(self) -> Dict[str, float]:
        """Get prices for all assets from CoinGecko in one API call"""
        try:
            # Get all coin IDs
            coin_ids = list(self.coingecko_mapping.values())
            coin_ids_str = ",".join(coin_ids)
            
            url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_ids_str}&vs_currencies=usd"
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Map back to asset symbols
                    prices = {}
                    for asset, coin_id in self.coingecko_mapping.items():
                        if coin_id in data and "usd" in data[coin_id]:
                            prices[asset] = data[coin_id]["usd"]
                            
                    return prices
                else:
                    logger.warning(f"CoinGecko API error: {response.status}")
                    return {}
                    
        except Exception as e:
            logger.error(f"Error getting CoinGecko prices: {e}")
            return {}

    async def _get_chainlink_price(self, asset: str) -> Optional[float]:
        """Get price from Chainlink price feed"""
        try:
            if not self.w3:
                return None
                
            feed_address = self.chainlink_feeds.get(asset.upper())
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

    async def _get_uniswap_price(self, asset: str) -> Optional[float]:
        """Get price from Uniswap V3 pools (simplified)"""
        try:
            # This is a simplified implementation
            # In production, you'd query Uniswap V3 pools directly
            # For now, return None to indicate not implemented
            return None
            
        except Exception as e:
            logger.error(f"Error getting Uniswap price for {asset}: {e}")
            return None

    async def _update_price_history(self, prices: Dict[str, float]):
        """Update price history for volatility calculations"""
        current_time = datetime.now()
        
        for asset, price in prices.items():
            if asset not in self.price_history:
                self.price_history[asset] = []
                
            self.price_history[asset].append({
                "price": price,
                "timestamp": current_time
            })
            
            # Keep only last 24 hours of data (assuming 1-minute intervals)
            cutoff_time = current_time - timedelta(hours=24)
            self.price_history[asset] = [
                entry for entry in self.price_history[asset]
                if entry["timestamp"] > cutoff_time
            ]

    async def calculate_volatility(self, asset: str, period_hours: int = 24) -> Optional[float]:
        """Calculate price volatility for an asset"""
        try:
            if asset not in self.price_history:
                return None
                
            history = self.price_history[asset]
            if len(history) < 2:
                return None
                
            # Calculate returns
            returns = []
            for i in range(1, len(history)):
                prev_price = history[i-1]["price"]
                curr_price = history[i]["price"]
                if prev_price > 0:
                    returns.append((curr_price - prev_price) / prev_price)
                    
            if len(returns) < 2:
                return None
                
            # Calculate standard deviation of returns
            mean_return = sum(returns) / len(returns)
            variance = sum((r - mean_return) ** 2 for r in returns) / (len(returns) - 1)
            volatility = variance ** 0.5
            
            # Annualize volatility (assuming 1-minute intervals)
            annualized_volatility = volatility * (365 * 24 * 60) ** 0.5
            
            return annualized_volatility
            
        except Exception as e:
            logger.error(f"Error calculating volatility for {asset}: {e}")
            return None

    async def get_market_metrics(self) -> Dict[str, Any]:
        """Get comprehensive market metrics"""
        try:
            prices = await self.get_all_prices()
            
            # Calculate market cap weighted metrics
            total_market_cap = 0
            weighted_volatility = 0
            total_weight = 0
            
            for asset, price in prices.items():
                # Get volatility
                volatility = await self.calculate_volatility(asset)
                if volatility:
                    # Use price as weight (simplified)
                    weight = price
                    weighted_volatility += volatility * weight
                    total_weight += weight
                    
            avg_volatility = weighted_volatility / total_weight if total_weight > 0 else 0
            
            # Calculate gas price (simplified)
            gas_price = await self._get_gas_price()
            
            return {
                "total_assets_tracked": len(prices),
                "average_volatility": round(avg_volatility, 4),
                "gas_price_gwei": gas_price,
                "last_updated": datetime.now().isoformat(),
                "price_sources": ["coingecko", "chainlink"],
                "top_gainers": await self._get_top_movers(prices, "gainers"),
                "top_losers": await self._get_top_movers(prices, "losers")
            }
            
        except Exception as e:
            logger.error(f"Error getting market metrics: {e}")
            return {}

    async def _get_gas_price(self) -> Optional[int]:
        """Get current gas price in Gwei"""
        try:
            if not self.w3:
                return None
                
            gas_price = self.w3.eth.gas_price
            return gas_price // 10**9  # Convert to Gwei
            
        except Exception as e:
            logger.error(f"Error getting gas price: {e}")
            return None

    async def _get_top_movers(self, prices: Dict[str, float], direction: str) -> List[Dict[str, Any]]:
        """Get top gaining or losing assets"""
        try:
            movers = []
            
            for asset in prices.keys():
                if asset in self.price_history and len(self.price_history[asset]) >= 2:
                    current_price = prices[asset]
                    # Get price from 1 hour ago (simplified)
                    hour_ago_price = self.price_history[asset][-60]["price"] if len(self.price_history[asset]) >= 60 else None
                    
                    if hour_ago_price and hour_ago_price > 0:
                        change_percent = ((current_price - hour_ago_price) / hour_ago_price) * 100
                        
                        movers.append({
                            "asset": asset,
                            "price": current_price,
                            "change_percent": round(change_percent, 2)
                        })
            
            # Sort by change percentage
            if direction == "gainers":
                movers.sort(key=lambda x: x["change_percent"], reverse=True)
            else:
                movers.sort(key=lambda x: x["change_percent"])
                
            return movers[:5]  # Top 5
            
        except Exception as e:
            logger.error(f"Error getting top movers: {e}")
            return []

    async def start_price_monitoring(self):
        """Start continuous price monitoring"""
        logger.info("Starting price monitoring service")
        
        while True:
            try:
                # Update all prices
                await self.get_all_prices()
                
                # Log current prices
                logger.info(f"Updated prices for {len(self.prices)} assets")
                
                # Wait 60 seconds before next update
                await asyncio.sleep(60)
                
            except Exception as e:
                logger.error(f"Error in price monitoring: {e}")
                await asyncio.sleep(60)

    async def cleanup(self):
        """Cleanup resources"""
        if self.session:
            await self.session.close()
        logger.info("Price feed service cleaned up")

