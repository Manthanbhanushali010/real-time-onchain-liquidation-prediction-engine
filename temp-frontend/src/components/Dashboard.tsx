import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import Header from './Header';
import AlertFeed from './AlertFeed';
import MainVisualization from './MainVisualization';
import AnalyticsPanel from './AnalyticsPanel';
import AlertDetailModal from './AlertDetailModal';
import { useWebSocket } from '../hooks/useWebSocket';

const Dashboard: React.FC = () => {
  const [selectedAlert, setSelectedAlert] = useState<any>(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const { alerts, marketData } = useWebSocket();

  const handleAlertClick = (alert: any) => {
    setSelectedAlert(alert);
    setIsModalOpen(true);
  };

  const closeModal = () => {
    setIsModalOpen(false);
    setSelectedAlert(null);
  };

  return (
    <div className="min-h-screen bg-primary-bg">
      <Header />
      
      <div className="flex h-screen pt-16">
        {/* Left Column - Alert Feed (30%) */}
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5 }}
          className="w-1/3 border-r border-border-dark"
        >
          <AlertFeed alerts={alerts} onAlertClick={handleAlertClick} />
        </motion.div>

        {/* Center Column - Main Visualization (45%) */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="w-[45%]"
        >
          <MainVisualization marketData={marketData} />
        </motion.div>

        {/* Right Column - Analytics Panel (25%) */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5, delay: 0.2 }}
          className="w-1/4 border-l border-border-dark"
        >
          <AnalyticsPanel />
        </motion.div>
      </div>

      {/* Alert Detail Modal */}
      {isModalOpen && selectedAlert && (
        <AlertDetailModal alert={selectedAlert} onClose={closeModal} />
      )}
    </div>
  );
};

export default Dashboard; 