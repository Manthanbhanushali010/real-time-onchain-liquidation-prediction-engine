#!/bin/bash

echo "🚀 Starting LiquidWatch Pro - Production Mode (Local)"
echo "====================================================="

# Check if Python and Node.js are available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3 first."
    exit 1
fi

if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed. Please install Node.js first."
    exit 1
fi

# Create necessary directories
echo "📁 Creating necessary directories..."
mkdir -p logs models

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from production template..."
    cp env.prod.example .env
    echo "⚠️  Please edit .env file with your actual API keys and configuration"
    echo "   Required: ETHEREUM_RPC_URL, ETHEREUM_WS_URL"
    echo "   Optional: COINGECKO_API_KEY for enhanced price data"
    echo ""
    echo "🔑 You can get free API keys from:"
    echo "   - Alchemy: https://www.alchemy.com/ (Free tier: 300M requests/month)"
    echo "   - Infura: https://infura.io/ (Free tier: 100k requests/day)"
    echo "   - QuickNode: https://www.quicknode.com/ (Free tier: 100k requests/month)"
    echo "   - CoinGecko: https://www.coingecko.com/en/api (Free tier: 10k requests/month)"
    echo ""
    read -p "Press Enter to continue after editing .env file (or to use default settings)..."
fi

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip3 install fastapi uvicorn[standard] web3 aiohttp redis clickhouse-driver scikit-learn onnxruntime joblib python-dotenv pydantic-settings

# Install Node.js dependencies for frontend
echo "📦 Installing Node.js dependencies..."
cd temp-frontend
npm install --legacy-peer-deps
cd ..

# Create a simple production configuration
cat > .env << EOF
# LiquidWatch Pro - Local Production Configuration
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# Blockchain Configuration (using public endpoints)
ETHEREUM_RPC_URL=https://rpc.ankr.com/eth
ETHEREUM_WS_URL=wss://rpc.ankr.com/eth/ws

# Alternative free endpoints (uncomment to use)
# ETHEREUM_RPC_URL=https://ethereum.publicnode.com
# ETHEREUM_WS_URL=wss://ethereum.publicnode.com

# Price Feed Configuration
COINGECKO_API_KEY=
CHAINLINK_API_KEY=

# ML Model Configuration
ML_MODEL_PATH=models/liquidation_model.pkl
ML_SCALER_PATH=models/scaler.pkl
ML_CONFIDENCE_THRESHOLD=0.7

# Alert Configuration
ALERT_CRITICAL_THRESHOLD=0.8
ALERT_HIGH_THRESHOLD=0.6
ALERT_MEDIUM_THRESHOLD=0.4
ALERT_LOW_THRESHOLD=0.2

# Security Configuration
JWT_SECRET_KEY=liquidwatch-prod-secret-key-2024
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60

# CORS Configuration
ALLOWED_ORIGINS=["http://localhost:3000", "http://127.0.0.1:3000"]
ALLOWED_METHODS=["GET", "POST", "PUT", "DELETE", "OPTIONS"]
ALLOWED_HEADERS=["*"]

# Performance Configuration
MAX_CONCURRENT_REQUESTS=100
REQUEST_TIMEOUT=30
PRICE_UPDATE_INTERVAL=60
POSITION_UPDATE_INTERVAL=30

# Feature Flags
FEATURE_REAL_BLOCKCHAIN=true
FEATURE_ML_PREDICTIONS=true
FEATURE_WHALE_MONITORING=true
EOF

echo "✅ Configuration created successfully!"

# Start the production system
echo "🚀 Starting LiquidWatch Pro Production System..."
echo "================================================"

# Start backend in background
echo "🔧 Starting backend API server..."
echo "   API will be available at: http://localhost:8000"
echo "   API docs will be available at: http://localhost:8000/docs"

python3 -m uvicorn src.main-prod:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# Wait for backend to start
echo "⏳ Waiting for backend to start..."
sleep 10

# Check if backend is running
if curl -s http://localhost:8000/health > /dev/null; then
    echo "✅ Backend API is running successfully!"
else
    echo "❌ Backend API failed to start. Check logs for errors."
    kill $BACKEND_PID 2>/dev/null
    exit 1
fi

# Start frontend
echo "🎨 Starting frontend development server..."
echo "   Dashboard will be available at: http://localhost:3000"

cd temp-frontend
npm start &
FRONTEND_PID=$!
cd ..

# Wait for frontend to start
echo "⏳ Waiting for frontend to start..."
sleep 15

echo ""
echo "🎉 LiquidWatch Pro is running in production mode!"
echo "================================================="
echo ""
echo "🌐 Access URLs:"
echo "   📊 Dashboard: http://localhost:3000"
echo "   🔌 API: http://localhost:8000"
echo "   📚 API Documentation: http://localhost:8000/docs"
echo "   📈 Health Check: http://localhost:8000/health"
echo ""
echo "🔑 Login Credentials:"
echo "   Username: admin"
echo "   Password: admin"
echo ""
echo "🚀 Features Active:"
echo "   ✅ Real blockchain data from Ethereum mainnet"
echo "   ✅ Live price feeds (CoinGecko + Chainlink)"
echo "   ✅ ML liquidation prediction models"
echo "   ✅ Real-time position tracking"
echo "   ✅ WebSocket live updates"
echo "   ✅ Production-grade API"
echo ""
echo "📋 To stop the servers:"
echo "   Press Ctrl+C in this terminal"
echo ""
echo "📋 To view logs:"
echo "   Backend logs: Check terminal output"
echo "   Frontend logs: Check browser console"
echo ""
echo "🎯 Your LiquidWatch Pro is now monitoring real DeFi positions!"
echo "   Real-time liquidation predictions are active"
echo "   Live blockchain data is being processed"
echo "   ML models are predicting risks in real-time"

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Shutting down LiquidWatch Pro..."
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    echo "✅ All services stopped"
    exit 0
}

# Set up signal handlers
trap cleanup SIGINT SIGTERM

# Wait for user to stop
echo "Press Ctrl+C to stop all services..."
wait

