#!/bin/bash
# Refresh ticker data for ticker.fit2run.com using its own ticker-data.py

cd /var/www/vhosts/ticker.fit2run.com/httpdocs

# Generate fresh data using local ticker-data.py
python3 ticker-data.py > /tmp/ticker_fit2run_new.json

# Check if generation was successful
if [ $? -eq 0 ] && [ -s /tmp/ticker_fit2run_new.json ]; then
    # Validate JSON
    if python3 -m json.tool /tmp/ticker_fit2run_new.json > /dev/null 2>&1; then
        # Copy as .js file for web access
        cp /tmp/ticker_fit2run_new.json ticker-data.js
        # Also keep as data.json for reference
        cp /tmp/ticker_fit2run_new.json data.json
        echo "Ticker.fit2run.com data refreshed successfully at $(date)"
    else
        echo "Generated JSON is invalid"
        exit 1
    fi
else
    echo "Failed to generate ticker data"
    exit 1
fi