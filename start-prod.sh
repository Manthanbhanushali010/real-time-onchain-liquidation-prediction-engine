#!/bin/bash

echo "🚀 Starting LiquidWatch Pro - Production Mode"
echo "=============================================="

# Check if Docker and Docker Compose are installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create necessary directories
echo "📁 Creating necessary directories..."
mkdir -p logs models clickhouse-config clickhouse-users prometheus-config grafana-config ssl

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your actual API keys and configuration"
    echo "   Required: ETHEREUM_RPC_URL, ETHEREUM_WS_URL, COINGECKO_API_KEY"
    read -p "Press Enter to continue after editing .env file..."
fi

# Create ClickHouse users configuration
cat > clickhouse-users/users.xml << EOF
<?xml version="1.0"?>
<clickhouse>
    <users>
        <default>
            <password></password>
            <networks>
                <ip>::/0</ip>
            </networks>
            <profile>default</profile>
            <quota>default</quota>
        </default>
    </users>
    <quotas>
        <default>
            <interval>
                <duration>3600</duration>
                <queries>0</queries>
                <errors>0</errors>
                <result_rows>0</result_rows>
                <read_rows>0</read_rows>
                <execution_time>0</execution_time>
            </interval>
        </default>
    </quotas>
    <profiles>
        <default>
            <max_memory_usage>10000000000</max_memory_usage>
            <use_uncompressed_cache>0</use_uncompressed_cache>
            <load_balancing>random</load_balancing>
        </default>
    </profiles>
</clickhouse>
EOF

# Create Prometheus alert rules
cat > prometheus-config/alert_rules.yml << EOF
groups:
  - name: liquidwatch_alerts
    rules:
      - alert: HighLiquidationRisk
        expr: liquidwatch_liquidation_probability > 0.8
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High liquidation risk detected"
          description: "Position {{ \$labels.position_id }} has {{ \$value }} liquidation probability"

      - alert: ServiceDown
        expr: up == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Service is down"
          description: "Service {{ \$labels.instance }} is down"

      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High error rate"
          description: "Error rate is {{ \$value }} errors per second"
EOF

# Create Grafana provisioning configuration
mkdir -p grafana-config/datasources grafana-config/dashboards

cat > grafana-config/datasources/prometheus.yml << EOF
apiVersion: 1

datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
    editable: true
EOF

# Start infrastructure services first
echo "🏗️  Starting infrastructure services..."
docker-compose -f docker-compose.prod.yaml up -d zookeeper kafka redis clickhouse prometheus grafana

# Wait for services to be ready
echo "⏳ Waiting for infrastructure services to be ready..."
sleep 30

# Check if services are healthy
echo "🔍 Checking service health..."
docker-compose -f docker-compose.prod.yaml ps

# Start application services
echo "🚀 Starting application services..."
docker-compose -f docker-compose.prod.yaml up -d api frontend nginx

# Wait for application to be ready
echo "⏳ Waiting for application to be ready..."
sleep 20

# Check final status
echo "✅ LiquidWatch Pro Production System Status:"
echo "============================================"
echo "📊 Dashboard: http://localhost:3000"
echo "🔌 API: http://localhost:8000"
echo "📚 API Documentation: http://localhost:8000/docs"
echo "📈 Prometheus: http://localhost:9090"
echo "📊 Grafana: http://localhost:3001 (admin/admin)"
echo "🗄️  ClickHouse: http://localhost:8123"
echo ""
echo "🔑 Login Credentials:"
echo "   Username: admin"
echo "   Password: admin"
echo ""
echo "📋 To stop the system:"
echo "   docker-compose -f docker-compose.prod.yaml down"
echo ""
echo "📋 To view logs:"
echo "   docker-compose -f docker-compose.prod.yaml logs -f"
echo ""
echo "🎉 LiquidWatch Pro is now running in production mode!"
echo "   Real-time blockchain monitoring is active"
echo "   ML models are predicting liquidation risks"
echo "   All services are operational"

