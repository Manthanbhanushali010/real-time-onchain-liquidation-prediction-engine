import React from 'react';
import { motion } from 'framer-motion';
import { Shield, Bell, Settings, LogOut, Clock, Wifi, Activity } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';

const Header: React.FC = () => {
  const { user, logout } = useAuth();
  const currentTime = new Date().toLocaleTimeString();

  return (
    <motion.header
      initial={{ opacity: 0, y: -20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="fixed top-0 left-0 right-0 z-50 bg-secondary-bg border-b border-border-dark backdrop-blur-md"
    >
      <div className="flex items-center justify-between px-6 py-4">
        {/* Logo and Title */}
        <div className="flex items-center space-x-4">
          <div className="w-10 h-10 bg-gradient-to-r from-accent-cyan to-accent-green rounded-lg flex items-center justify-center">
            <Shield className="w-6 h-6 text-primary-bg" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-gradient">LiquidWatch Pro</h1>
            <p className="text-xs text-text-secondary">Real-time Risk Management</p>
          </div>
        </div>

        {/* System Status Indicators */}
        <div className="flex items-center space-x-6">
          <div className="flex items-center space-x-2">
            <div className="status-dot online"></div>
            <span className="text-sm text-text-secondary">Data Feed</span>
          </div>
          <div className="flex items-center space-x-2">
            <div className="status-dot online"></div>
            <span className="text-sm text-text-secondary">ML Model</span>
          </div>
          <div className="flex items-center space-x-2">
            <div className="status-dot online"></div>
            <span className="text-sm text-text-secondary">Alerts</span>
          </div>
        </div>

        {/* Time and User Info */}
        <div className="flex items-center space-x-4">
          <div className="flex items-center space-x-2 text-text-secondary">
            <Clock className="w-4 h-4" />
            <span className="text-sm font-mono">{currentTime}</span>
          </div>
          
          <div className="flex items-center space-x-2">
            <Wifi className="w-4 h-4 text-accent-green" />
            <span className="text-sm text-text-secondary">Connected</span>
          </div>

          <div className="flex items-center space-x-2">
            <Activity className="w-4 h-4 text-accent-cyan" />
            <span className="text-sm text-text-secondary">Live</span>
          </div>

          {/* User Profile */}
          <div className="flex items-center space-x-2">
            <div className="w-8 h-8 bg-accent-cyan rounded-full flex items-center justify-center">
              <span className="text-xs font-bold text-primary-bg">
                {user?.username?.charAt(0).toUpperCase() || 'A'}
              </span>
            </div>
            <div className="text-sm">
              <p className="text-text-primary font-medium">{user?.username || 'Admin'}</p>
              <p className="text-text-secondary text-xs">{user?.role || 'Administrator'}</p>
            </div>
          </div>

          {/* Action Buttons */}
          <div className="flex items-center space-x-2">
            <button className="p-2 text-text-secondary hover:text-text-primary transition-colors duration-200">
              <Bell className="w-5 h-5" />
            </button>
            <button className="p-2 text-text-secondary hover:text-text-primary transition-colors duration-200">
              <Settings className="w-5 h-5" />
            </button>
            <button 
              onClick={logout}
              className="p-2 text-text-secondary hover:text-accent-red transition-colors duration-200"
            >
              <LogOut className="w-5 h-5" />
            </button>
          </div>
        </div>
      </div>
    </motion.header>
  );
};

export default Header; 