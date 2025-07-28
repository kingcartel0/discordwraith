#!/bin/bash

# Deployment Launcher - UNIFIED deployment system for stability
echo "🚀 Starting CARTEL UNIFIED deployment launcher..."

# Export environment variables for child processes
export NODE_ENV=production
export PORT=5000

# Kill any existing processes to prevent conflicts
echo "🧹 Cleaning up existing processes..."
pkill -f "python3.*\.py" 2>/dev/null || true
pkill -f "node.*server\.js" 2>/dev/null || true
sleep 3

# Start ONLY the web server - Discord bots handled by Replit Workflows
echo "🌐 Starting web server (Discord bots managed by Replit Workflows)..."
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