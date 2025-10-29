import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { AlertTriangle, Clock, DollarSign, Eye } from 'lucide-react';

interface AlertFeedProps {
  alerts: any[];
  onAlertClick: (alert: any) => void;
}

const AlertFeed: React.FC<AlertFeedProps> = ({ alerts, onAlertClick }) => {
  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical':
        return 'alert-critical';
      case 'high':
        return 'alert-high';
      case 'medium':
        return 'alert-medium';
      default:
        return 'alert-medium';
    }
  };

  const getSeverityIcon = (severity: string) => {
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

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="p-6 border-b border-border-dark">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <AlertTriangle className="w-5 h-5 text-accent-red animate-pulse" />
            <h2 className="text-lg font-semibold text-text-primary">Live Liquidation Alerts</h2>
          </div>
          <div className="text-sm text-text-secondary">
            {alerts.length} active
          </div>
        </div>
      </div>

      {/* Alerts List */}
      <div className="flex-1 overflow-y-auto scrollbar-thin">
        <AnimatePresence>
          {alerts.map((alert, index) => (
            <motion.div
              key={alert.id}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              transition={{ duration: 0.3, delay: index * 0.1 }}
              className={`m-4 p-4 rounded-lg border ${getSeverityColor(alert.severity)} cursor-pointer hover:shadow-glow transition-all duration-200`}
              onClick={() => onAlertClick(alert)}
            >
              <div className="flex items-start justify-between mb-3">
                <div className="flex items-center space-x-2">
                  <AlertTriangle className={`w-4 h-4 ${getSeverityIcon(alert.severity)}`} />
                  <span className="text-sm font-medium capitalize">{alert.severity}</span>
                </div>
                <div className="text-xs text-text-secondary">
                  {new Date(alert.timestamp).toLocaleTimeString()}
                </div>
              </div>

              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs text-text-secondary">Protocol</span>
                  <span className="text-sm font-mono text-text-primary">{alert.protocol}</span>
                </div>

                <div className="flex items-center justify-between">
                  <span className="text-xs text-text-secondary">User</span>
                  <span className="text-sm font-mono text-text-primary">{formatAddress(alert.user_address)}</span>
                </div>

                <div className="flex items-center justify-between">
                  <span className="text-xs text-text-secondary">Probability</span>
                  <span className="text-sm font-semibold text-text-primary">
                    {(alert.probability * 100).toFixed(1)}%
                  </span>
                </div>

                <div className="flex items-center justify-between">
                  <span className="text-xs text-text-secondary">Value at Risk</span>
                  <span className="text-sm font-semibold text-text-primary flex items-center">
                    <DollarSign className="w-3 h-3 mr-1" />
                    {formatValue(alert.value_at_risk)}
                  </span>
                </div>

                <div className="flex items-center justify-between">
                  <span className="text-xs text-text-secondary">Time to Liquidation</span>
                  <span className="text-sm font-semibold text-text-primary flex items-center">
                    <Clock className="w-3 h-3 mr-1" />
                    {alert.time_to_liquidation}m
                  </span>
                </div>
              </div>

              <div className="mt-3 pt-3 border-t border-current border-opacity-20">
                <button className="w-full btn-secondary text-xs flex items-center justify-center space-x-1">
                  <Eye className="w-3 h-3" />
                  <span>View Details</span>
                </button>
              </div>
            </motion.div>
          ))}
        </AnimatePresence>

        {alerts.length === 0 && (
          <div className="flex items-center justify-center h-64 text-text-secondary">
            <div className="text-center">
              <AlertTriangle className="w-12 h-12 mx-auto mb-4 opacity-50" />
              <p>No active alerts</p>
              <p className="text-xs">Monitoring for liquidation risks...</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default AlertFeed; 