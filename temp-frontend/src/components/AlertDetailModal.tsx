import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, AlertTriangle, Clock, DollarSign, TrendingUp, Shield, Download } from 'lucide-react';

interface AlertDetailModalProps {
  alert: any;
  onClose: () => void;
}

const AlertDetailModal: React.FC<AlertDetailModalProps> = ({ alert, onClose }) => {
  const formatAddress = (address: string) => {
    return `${address.slice(0, 6)}...${address.slice(-4)}`;
  };

  const formatValue = (value: number) => {
    if (value >= 1000000) {
      return `$${(value / 1000000).toFixed(1)}M`;
    } else if (value >= 1000) {
      return `$${(value / 1000).toFixed(1)}K`;
    }
    return `$${value.toFixed(0)}`;
  };

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical':
        return 'text-accent-red';
      case 'high':
        return 'text-accent-orange';
      case 'medium':
        return 'text-warning';
      default:
        return 'text-warning';
    }
  };

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4"
        onClick={onClose}
      >
        <motion.div
          initial={{ opacity: 0, scale: 0.9, y: 20 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.9, y: 20 }}
          transition={{ duration: 0.3 }}
          className="bg-card-bg rounded-lg border border-border-dark w-full max-w-4xl max-h-[90vh] overflow-hidden"
          onClick={(e) => e.stopPropagation()}
        >
          {/* Header */}
          <div className="p-6 border-b border-border-dark flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${getSeverityColor(alert.severity)} bg-opacity-20`}>
                <AlertTriangle className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-xl font-semibold text-text-primary">Liquidation Alert Details</h2>
                <p className="text-sm text-text-secondary">
                  {alert.protocol} • {formatAddress(alert.user_address)}
                </p>
              </div>
            </div>
            <button
              onClick={onClose}
              className="p-2 text-text-secondary hover:text-text-primary transition-colors duration-200"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Content */}
          <div className="p-6 overflow-y-auto max-h-[calc(90vh-120px)]">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Left Column - Position Details */}
              <div className="space-y-6">
                <div className="card">
                  <h3 className="text-lg font-semibold text-text-primary mb-4 flex items-center">
                    <Shield className="w-5 h-5 mr-2" />
                    Position Details
                  </h3>
                  <div className="space-y-3">
                    <div className="flex justify-between">
                      <span className="text-text-secondary">Protocol</span>
                      <span className="font-mono text-text-primary">{alert.protocol}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-text-secondary">User Address</span>
                      <span className="font-mono text-text-primary">{formatAddress(alert.user_address)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-text-secondary">Health Factor</span>
                      <span className="text-accent-red font-semibold">1.05</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-text-secondary">Liquidation Threshold</span>
                      <span className="text-text-primary">1.0</span>
                    </div>
                  </div>
                </div>

                <div className="card">
                  <h3 className="text-lg font-semibold text-text-primary mb-4 flex items-center">
                    <TrendingUp className="w-5 h-5 mr-2" />
                    Risk Analysis
                  </h3>
                  <div className="space-y-3">
                    <div className="flex justify-between">
                      <span className="text-text-secondary">Liquidation Probability</span>
                      <span className="font-semibold text-accent-red">
                        {(alert.probability * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-text-secondary">Value at Risk</span>
                      <span className="font-semibold text-text-primary">
                        {formatValue(alert.value_at_risk)}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-text-secondary">Time to Liquidation</span>
                      <span className="font-semibold text-accent-orange flex items-center">
                        <Clock className="w-4 h-4 mr-1" />
                        {alert.time_to_liquidation} minutes
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-text-secondary">Confidence Score</span>
                      <span className="font-semibold text-accent-cyan">87%</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Right Column - Analysis & Actions */}
              <div className="space-y-6">
                <div className="card">
                  <h3 className="text-lg font-semibold text-text-primary mb-4">Contributing Factors</h3>
                  <div className="space-y-2">
                    {[
                      'Low health factor (1.05)',
                      'High market volatility',
                      'Recent price decline in collateral',
                      'Large position size',
                      'High gas prices affecting execution'
                    ].map((factor, index) => (
                      <div key={index} className="flex items-center space-x-2">
                        <div className="w-2 h-2 bg-accent-red rounded-full"></div>
                        <span className="text-sm text-text-secondary">{factor}</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="card">
                  <h3 className="text-lg font-semibold text-text-primary mb-4">Recommended Actions</h3>
                  <div className="space-y-3">
                    <div className="p-3 bg-accent-red/10 border border-accent-red/30 rounded-lg">
                      <div className="font-semibold text-accent-red mb-1">Immediate Actions</div>
                      <div className="text-sm text-text-secondary">
                        • Add collateral to increase health factor<br/>
                        • Repay debt to reduce risk<br/>
                        • Consider hedging strategies
                      </div>
                    </div>
                    <div className="p-3 bg-accent-orange/10 border border-accent-orange/30 rounded-lg">
                      <div className="font-semibold text-accent-orange mb-1">Monitoring</div>
                      <div className="text-sm text-text-secondary">
                        • Set up automated alerts<br/>
                        • Monitor market conditions<br/>
                        • Track gas price trends
                      </div>
                    </div>
                  </div>
                </div>

                <div className="card">
                  <h3 className="text-lg font-semibold text-text-primary mb-4">Export & Actions</h3>
                  <div className="space-y-3">
                    <button className="w-full btn-primary flex items-center justify-center space-x-2">
                      <Download className="w-4 h-4" />
                      <span>Export Position Data</span>
                    </button>
                    <button className="w-full btn-secondary flex items-center justify-center space-x-2">
                      <Shield className="w-4 h-4" />
                      <span>Set Custom Alert</span>
                    </button>
                    <button className="w-full btn-secondary flex items-center justify-center space-x-2">
                      <TrendingUp className="w-4 h-4" />
                      <span>Monitor Position</span>
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
};

export default AlertDetailModal; 