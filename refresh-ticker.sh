#!/bin/bash
cd /var/www/vhosts/ticker.fit2run.com/httpdocs

# Generate ticker data
python3 ticker-data-fixed.py > /tmp/ticker_data_new.json 2>/tmp/ticker_error.log

# If successful and file has content
if [ $? -eq 0 ] && [ -s /tmp/ticker_data_new.json ]; then
    # Move to production
    mv /tmp/ticker_data_new.json data.json
    cp data.json ticker-data.js
    echo "Ticker refreshed at $(date)"
else
    echo "Failed to generate ticker data at $(date)"
    cat /tmp/ticker_error.log
fi