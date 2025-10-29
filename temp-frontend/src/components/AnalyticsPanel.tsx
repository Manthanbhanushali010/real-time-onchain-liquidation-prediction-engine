import React from 'react';
import { motion } from 'framer-motion';
import { TrendingUp, AlertTriangle, Whale, Activity } from 'lucide-react';

const AnalyticsPanel: React.FC = () => {
  const formatValue = (value: number) => {
    if (value >= 1000000000) {
      return `$${(value / 1000000000).toFixed(1)}B`;
    } else if (value >= 1000000) {
      return `$${(value / 1000000).toFixed(1)}M`;
    } else if (value >= 1000) {
      return `$${(value / 1000).toFixed(1)}K`;
    }
    return `$${value.toFixed(0)}`;
  };

  return (
    <div className="h-full flex flex-col">
      {/* Market Overview */}
      <div className="p-6 border-b border-border-dark">
        <div className="flex items-center space-x-2 mb-4">
          <TrendingUp className="w-5 h-5 text-accent-cyan" />
          <h2 className="text-lg font-semibold text-text-primary">Market Overview</h2>
        </div>
        
        <div className="space-y-3">
          <div className="flex justify-between items-center">
            <span className="text-sm text-text-secondary">Total TVL</span>
            <span className="text-sm font-semibold text-text-primary">$2.4B</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-sm text-text-secondary">Avg Health Factor</span>
            <span className="text-sm font-semibold text-accent-green">1.8</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-sm text-text-secondary">Gas Price</span>
            <span className="text-sm font-semibold text-text-primary">45 gwei</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-sm text-text-secondary">Market Volatility</span>
            <span className="text-sm font-semibold text-accent-orange">4.2%</span>
          </div>
        </div>
      </div>

      {/* Top Risky Assets */}
      <div className="flex-1 p-6 border-b border-border-dark">
        <div className="flex items-center space-x-2 mb-4">
          <AlertTriangle className="w-5 h-5 text-accent-red" />
          <h2 className="text-lg font-semibold text-text-primary">Top Risky Assets</h2>
        </div>
        
        <div className="space-y-3">
          {[
            { asset: 'WETH', protocol: 'Aave V3', probability: 0.85, exposure: 1500000, positions: 45 },
            { asset: 'WBTC', protocol: 'Compound V3', probability: 0.72, exposure: 890000, positions: 23 },
            { asset: 'LINK', protocol: 'Aave V3', probability: 0.68, exposure: 420000, positions: 67 },
            { asset: 'UNI', protocol: 'MakerDAO', probability: 0.61, exposure: 280000, positions: 34 },
          ].map((item, index) => (
            <motion.div
              key={item.asset}
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.3, delay: index * 0.1 }}
              className="p-3 bg-card-bg rounded-lg border border-border-dark hover:border-accent-red/30 transition-colors duration-200"
            >
              <div className="flex justify-between items-start mb-2">
                <div>
                  <div className="font-semibold text-text-primary">{item.asset}</div>
                  <div className="text-xs text-text-secondary">{item.protocol}</div>
                </div>
                <div className="text-right">
                  <div className="text-sm font-semibold text-accent-red">
                    {(item.probability * 100).toFixed(0)}%
                  </div>
                  <div className="text-xs text-text-secondary">Risk</div>
                </div>
              </div>
              <div className="flex justify-between text-xs text-text-secondary">
                <span>Exposure: {formatValue(item.exposure)}</span>
                <span>{item.positions} positions</span>
              </div>
            </motion.div>
          ))}
        </div>
      </div>

      {/* Whale Activity */}
      <div className="flex-1 p-6">
        <div className="flex items-center space-x-2 mb-4">
          <Whale className="w-5 h-5 text-accent-cyan" />
          <h2 className="text-lg font-semibold text-text-primary">Whale Activity</h2>
        </div>
        
        <div className="space-y-3">
          {[
            { address: '0x1234...5678', action: 'Borrow', asset: 'WETH', amount: 500, value: 1000000, time: '2m ago' },
            { address: '0xabcd...efgh', action: 'Repay', asset: 'USDC', amount: 100000, value: 100000, time: '5m ago' },
            { address: '0x9876...4321', action: 'Supply', asset: 'WBTC', amount: 10, value: 400000, time: '8m ago' },
            { address: '0xfedc...ba98', action: 'Withdraw', asset: 'LINK', amount: 50000, value: 750000, time: '12m ago' },
          ].map((activity, index) => (
            <motion.div
              key={`${activity.address}-${activity.time}`}
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.3, delay: index * 0.1 }}
              className="p-3 bg-card-bg rounded-lg border border-border-dark hover:border-accent-cyan/30 transition-colors duration-200"
            >
              <div className="flex justify-between items-start mb-2">
                <div>
                  <div className="font-mono text-sm text-text-primary">{activity.address}</div>
                  <div className="text-xs text-text-secondary">{activity.action} {activity.asset}</div>
                </div>
                <div className="text-right">
                  <div className="text-sm font-semibold text-text-primary">
                    {formatValue(activity.value)}
                  </div>
                  <div className="text-xs text-text-secondary">{activity.time}</div>
                </div>
              </div>
              <div className="text-xs text-text-secondary">
                Amount: {activity.amount.toLocaleString()} {activity.asset}
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default AnalyticsPanel; 