#!/bin/bash

echo "🚀 Starting Ticker.Fit2Run.com Development Environment"
echo "======================================================="
echo ""

cd /var/www/vhosts/ticker.fit2run.com/httpdocs/

echo "📁 Working Directory: $(pwd)"
echo "🔄 Refreshing ticker data..."
./refresh-ticker.sh

echo ""
echo "🌐 Development Server Starting..."
echo "   Main Ticker: http://localhost:8080/stock-ticker.html"
echo "   API Endpoint: http://localhost:8080/ticker-api.php"
echo ""
echo "💡 Hot-reload enabled - edit files and refresh browser to see changes"
echo "⏹️  Press Ctrl+C to stop"
echo ""

python3 dev-server.py