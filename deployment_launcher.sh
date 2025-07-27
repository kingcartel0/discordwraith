#!/bin/bash

# Deployment Launcher - Ensures all critical systems start on deployment
echo "🚀 Starting CARTEL deployment launcher..."

# Export environment variables for child processes
export NODE_ENV=production
export PORT=5000

# Function to start a service in background
start_service() {
    local service_name="$1"
    local command="$2"
    echo "📡 Starting $service_name..."
    nohup $command > "/tmp/${service_name}.log" 2>&1 &
    local pid=$!
    echo "✅ $service_name started with PID $pid"
    echo $pid > "/tmp/${service_name}.pid"
}

# Start health monitor first
echo "🔍 Starting deployment health monitor..."
python3 deployment_health_monitor.py &
HEALTH_PID=$!
echo "✅ Health monitor started with PID $HEALTH_PID"

# Start web server
echo "🌐 Starting web server..."
node server.js &
WEB_PID=$!
echo "✅ Web server started with PID $WEB_PID"

# Wait for web server to be ready
sleep 10

echo "🎯 Web server and health monitor started!"
echo "📊 Service status:"
ps aux | grep -E "(node|python3)" | grep -v grep | while read line; do
    echo "  $line"
done

# Function to handle shutdown
cleanup() {
    echo "🛑 Shutting down services..."
    kill $WEB_PID 2>/dev/null
    kill $HEALTH_PID 2>/dev/null
    
    # Kill all Python Discord bot processes
    pkill -f "python3.*\.py" 2>/dev/null
    
    echo "✅ Shutdown complete"
    exit 0
}

# Set up signal handlers
trap cleanup SIGTERM SIGINT

# Keep the main process alive and monitor critical services
while true; do
    # Check if web server is still running
    if ! kill -0 $WEB_PID 2>/dev/null; then
        echo "🚨 Web server crashed! Restarting..."
        node server.js &
        WEB_PID=$!
    fi
    
    # Check if health monitor is still running
    if ! kill -0 $HEALTH_PID 2>/dev/null; then
        echo "🔄 Health monitor crashed! Restarting..."
        python3 deployment_health_monitor.py &
        HEALTH_PID=$!
    fi
    
    sleep 30
done