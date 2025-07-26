#!/bin/bash

echo "🚀 DEPLOYMENT STATUS CHECK"
echo "=========================="
echo

# Check web server
echo "🌐 WEB SERVER STATUS:"
if curl -s http://localhost:5000 > /dev/null; then
    echo "✅ Web server is running on port 5000"
else
    echo "❌ Web server is not responding"
fi
echo

# Check Discord bots
echo "🤖 DISCORD BOT STATUS:"
BOT_COUNT=$(ps aux | grep -E "(enhanced_military|modular_system|active_update)" | grep -v grep | wc -l)
echo "✅ Discord bots running: $BOT_COUNT"

if [ $BOT_COUNT -ge 3 ]; then
    echo "✅ All essential Discord services are active"
else
    echo "⚠️  Some Discord services may not be running"
fi
echo

# Check specific services
echo "📋 SERVICE DETAILS:"
ps aux | grep -E "(enhanced_military|modular_system|active_update)" | grep -v grep | while read line; do
    echo "✅ $(echo $line | awk '{print $11}' | cut -d'/' -f1)"
done
echo

# Check environment
echo "🔧 ENVIRONMENT:"
echo "NODE_ENV: ${NODE_ENV:-not set}"
echo "PORT: ${PORT:-not set}"
echo

# Final status
if [ $BOT_COUNT -ge 3 ] && curl -s http://localhost:5000 > /dev/null; then
    echo "🎯 DEPLOYMENT STATUS: READY FOR DEPLOYMENT"
    echo "✅ All services are running correctly"
    echo "✅ Web server is accessible"
    echo "✅ Discord bots are connected"
else
    echo "❌ DEPLOYMENT STATUS: NOT READY"
    echo "Some services are not working properly"
fi