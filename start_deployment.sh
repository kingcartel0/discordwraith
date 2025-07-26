#!/bin/bash

# Deployment startup script for Discord Military Flight Tracker
echo "🚀 Starting Discord Military Flight Tracker deployment..."

# Set environment variables for deployment
export NODE_ENV=production
export PORT=5000

# Create logs directory if it doesn't exist
mkdir -p logs

# Function to start service with logging and error handling
start_service() {
    local service_name="$1"
    local script_name="$2"
    echo "▶️ Starting $service_name..."
    
    # Check if the script exists
    if [ ! -f "$script_name" ]; then
        echo "❌ Script $script_name not found!"
        return 1
    fi
    
    # Find the correct Python executable
    PYTHON_CMD=""
    if command -v python3 > /dev/null 2>&1; then
        PYTHON_CMD="python3"
    elif command -v python > /dev/null 2>&1; then
        PYTHON_CMD="python"
    else
        echo "❌ Python not found!"
        return 1
    fi
    
    # Start the service in background
    nohup $PYTHON_CMD "$script_name" > "logs/$service_name.log" 2>&1 &
    local pid=$!
    echo "✅ $service_name started (PID: $pid)"
    
    # Give it a moment to start
    sleep 2
    
    # Check if it's still running
    if ps -p $pid > /dev/null; then
        echo "✅ $service_name confirmed running"
    else
        echo "❌ $service_name failed to start - check logs/$service_name.log"
    fi
}

# Install dependencies
echo "🔧 Installing dependencies..."
npm install

echo "🤖 Starting Discord bots and services..."

# Start the main modular bot system (handles multiple features)
start_service "modular_bot" "modular_system_manager.py"

# Start the enhanced military tracker
start_service "military_tracker" "enhanced_military_tracker.py"

# Start the active update tracker
start_service "update_tracker" "active_update_tracker.py"

# Wait a moment for services to initialize
echo "⏳ Waiting for services to initialize..."
sleep 5

# Check service status
echo "📊 Service Status:"
ps aux | grep python | grep -E "(modular_system|enhanced_military|active_update)" | grep -v grep || echo "No Python services found"

# Start the web server (this keeps the deployment alive)
echo "🌐 Starting web server on port $PORT..."
echo "🔗 Server will be available at port $PORT"

# Start the server with proper error handling
if command -v node > /dev/null 2>&1; then
    node server.js
else
    echo "❌ Node.js not found!"
    exit 1
fi