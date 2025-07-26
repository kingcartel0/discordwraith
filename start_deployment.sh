#!/bin/bash

# Deployment startup script for Discord Military Flight Tracker
echo "🚀 Starting Discord Military Flight Tracker deployment..."

# Create logs directory if it doesn't exist
mkdir -p logs

# Function to start service with logging
start_service() {
    local service_name="$1"
    local command="$2"
    echo "▶️ Starting $service_name..."
    nohup $command > logs/$service_name.log 2>&1 &
    echo "✅ $service_name started (PID: $!)"
}

# Start essential services
echo "🔧 Installing dependencies..."
npm install

echo "🤖 Starting Discord bots and services..."

# Start the main modular bot system (handles multiple features)
start_service "modular_bot" "python3 modular_system_manager.py"

# Start the enhanced military tracker
start_service "military_tracker" "python3 enhanced_military_tracker.py"

# Start the active update tracker
start_service "update_tracker" "python3 active_update_tracker.py"

# Start the web server (this keeps the deployment alive)
echo "🌐 Starting web server on port 5000..."
PORT=5000 node server.js

# If web server exits, restart it
echo "⚠️ Web server stopped, restarting..."
exec PORT=5000 node server.js