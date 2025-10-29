import { useState, useEffect } from 'react';

export const useWebSocket = () => {
  const [alerts, setAlerts] = useState<any[]>([]);
  const [marketData, setMarketData] = useState<any>({});

  useEffect(() => {
    // Demo WebSocket connection for development
    // In production, this would connect to the actual WebSocket endpoints
    
    // Simulate real-time alerts
    const alertInterval = setInterval(() => {
      const newAlert = {
        id: `alert_${Date.now()}`,
        severity: Math.random() > 0.7 ? 'critical' : Math.random() > 0.5 ? 'high' : 'medium',
        protocol: ['aave_v3', 'compound_v3', 'makerdao'][Math.floor(Math.random() * 3)],
        user_address: `0x${Math.random().toString(16).substr(2, 40)}`,
        probability: Math.random() * 0.9 + 0.1,
        value_at_risk: Math.random() * 1000000 + 100000,
        time_to_liquidation: Math.floor(Math.random() * 120) + 30,
        timestamp: new Date().toISOString(),
      };
      
      setAlerts(prev => [newAlert, ...prev.slice(0, 49)]); // Keep last 50 alerts
    }, 5000);

    // Simulate market data updates
    const marketInterval = setInterval(() => {
      setMarketData({
        total_tvl: Math.random() * 5000000000 + 1000000000,
        average_health_factor: Math.random() * 0.5 + 1.5,
        gas_price: Math.floor(Math.random() * 100) + 20,
        market_volatility: Math.random() * 0.1 + 0.02,
        total_positions_monitored: Math.floor(Math.random() * 10000) + 50000,
        high_risk_positions: Math.floor(Math.random() * 1000) + 100,
        predicted_liquidations_24h: Math.floor(Math.random() * 50) + 10,
        total_value_at_risk: Math.random() * 100000000 + 10000000,
        timestamp: new Date().toISOString(),
      });
    }, 10000);

    return () => {
      clearInterval(alertInterval);
      clearInterval(marketInterval);
    };
  }, []);

  return { alerts, marketData };
}; 