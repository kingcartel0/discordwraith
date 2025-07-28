#!/bin/bash

# Simple Deployment Status Monitor
# Shows the status of all Discord bot services for deployment verification

echo "🚀 CARTEL Discord Bot Deployment Status"
echo "========================================"
echo ""

# Check running Python processes
echo "📡 Discord Bot Services:"
ps aux | grep -E "python3.*\.py" | grep -v grep | while read line; do
    echo "  ✅ $line"
done

echo ""

# Check if web server is running
WEB_COUNT=$(ps aux | grep -E "node.*server\.js" | grep -v grep | wc -l)
if [ $WEB_COUNT -gt 0 ]; then
    echo "🌐 Web Server: ✅ RUNNING"
    ps aux | grep -E "node.*server\.js" | grep -v grep | while read line; do
        echo "  $line"
    done
else
    echo "🌐 Web Server: ❌ NOT RUNNING"
fi

echo ""

# Count total services
TOTAL_BOTS=$(ps aux | grep -E "python3.*\.py" | grep -v grep | wc -l)
echo "📊 Summary: $TOTAL_BOTS Discord bot services running"

# Check specific critical services
echo ""
echo "🎯 Critical Services Status:"

SERVICES=(
    "fix_city_monitor_system.py"
    "server_description_rotator.py"
    "enhanced_comprehensive_military_tracker.py"
    "comprehensive_real_transponder_tracker.py"
    "discord_discovery_manager.py"
    "robust_deployment_tracker.py"
    "comprehensive_update_tracker.py"
)

for service in "${SERVICES[@]}"; do
    if ps aux | grep -E "python3.*$service" | grep -v grep > /dev/null; then
        echo "  ✅ $service"
    else
        echo "  ❌ $service"
    fi
done

echo ""
echo "🔗 Deployment URL: https://c625fd0a-1f76-4013-8e8a-f3315269c961-00-1sqfewcm4rqo4.picard.replit.dev"
echo "🎯 All services managed by Replit Workflows for maximum stability"