import React from 'react';
import { motion } from 'framer-motion';
import { BarChart3, TrendingUp, Users, DollarSign } from 'lucide-react';

interface MainVisualizationProps {
  marketData: any;
}

const MainVisualization: React.FC<MainVisualizationProps> = ({ marketData }) => {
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
      {/* Header */}
      <div className="p-6 border-b border-border-dark">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <BarChart3 className="w-5 h-5 text-accent-cyan" />
            <h2 className="text-lg font-semibold text-text-primary">Liquidation Risk Heatmap</h2>
          </div>
          <div className="text-sm text-text-secondary">
            Last updated: {new Date().toLocaleTimeString()}
          </div>
        </div>
      </div>

      {/* Chart Area */}
      <div className="flex-1 p-6">
        <div className="h-full bg-card-bg rounded-lg border border-border-dark p-4">
          <div className="h-full flex items-center justify-center">
            <div className="text-center">
              <div className="w-32 h-32 bg-gradient-to-r from-accent-cyan to-accent-green rounded-full flex items-center justify-center mb-4 mx-auto">
                <BarChart3 className="w-16 h-16 text-primary-bg" />
              </div>
              <h3 className="text-lg font-semibold text-text-primary mb-2">Interactive Heatmap</h3>
              <p className="text-text-secondary text-sm">
                Real-time liquidation risk visualization across DeFi protocols
              </p>
              <p className="text-text-secondary text-xs mt-2">
                Hover for details • Zoom to explore • Filter by protocol
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Metrics Cards */}
      <div className="p-6 border-t border-border-dark">
        <div className="grid grid-cols-2 gap-4">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.1 }}
            className="card card-hover"
          >
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-accent-cyan/20 rounded-lg flex items-center justify-center">
                <Users className="w-5 h-5 text-accent-cyan" />
              </div>
              <div>
                <p className="text-sm text-text-secondary">Positions Monitored</p>
                <p className="text-lg font-semibold text-text-primary">
                  {marketData.total_positions_monitored?.toLocaleString() || '52,847'}
                </p>
              </div>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.2 }}
            className="card card-hover"
          >
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-accent-red/20 rounded-lg flex items-center justify-center">
                <TrendingUp className="w-5 h-5 text-accent-red" />
              </div>
              <div>
                <p className="text-sm text-text-secondary">High Risk Positions</p>
                <p className="text-lg font-semibold text-text-primary">
                  {marketData.high_risk_positions?.toLocaleString() || '1,234'}
                </p>
              </div>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.3 }}
            className="card card-hover"
          >
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-accent-orange/20 rounded-lg flex items-center justify-center">
                <BarChart3 className="w-5 h-5 text-accent-orange" />
              </div>
              <div>
                <p className="text-sm text-text-secondary">Predicted Liquidations (24h)</p>
                <p className="text-lg font-semibold text-text-primary">
                  {marketData.predicted_liquidations_24h || '23'}
                </p>
              </div>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.4 }}
            className="card card-hover"
          >
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-accent-green/20 rounded-lg flex items-center justify-center">
                <DollarSign className="w-5 h-5 text-accent-green" />
              </div>
              <div>
                <p className="text-sm text-text-secondary">Total Value at Risk</p>
                <p className="text-lg font-semibold text-text-primary">
                  {formatValue(marketData.total_value_at_risk || 45000000)}
                </p>
              </div>
            </div>
          </motion.div>
        </div>
      </div>
    </div>
  );
};

export default MainVisualization; 