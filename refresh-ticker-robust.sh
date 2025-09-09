#!/bin/bash
# Robust ticker refresh with auto-recovery and monitoring
# This version ensures ticker NEVER stays down

cd /var/www/vhosts/ticker.fit2run.com/httpdocs

# Function to send critical alert
send_alert() {
    echo "[$(date)] TICKER CRITICAL: $1" >> /var/www/vhosts/socre8ive.com/httpdocs/dev/CRITICAL_ALERTS.log
}

# Function to test database connection
test_database() {
    /var/www/vhosts/socre8ive.com/httpdocs/dev/q "SELECT 1" > /dev/null 2>&1
    return $?
}

# Function to restart MySQL if needed
restart_mysql_if_needed() {
    if ! test_database; then
        echo "[$(date)] Database connection failed, attempting MySQL restart"
        systemctl restart mariadb 2>/dev/null || systemctl restart mysql 2>/dev/null
        sleep 2
        if test_database; then
            echo "[$(date)] Database connection restored after MySQL restart"
            return 0
        else
            return 1
        fi
    fi
    return 0
}

# Maximum retry attempts
MAX_RETRIES=3
RETRY_COUNT=0
SUCCESS=0

while [ $RETRY_COUNT -lt $MAX_RETRIES ] && [ $SUCCESS -eq 0 ]; do
    # Ensure database is accessible
    restart_mysql_if_needed
    
    # Generate fresh data
    python3 ticker-data-fixed.py > /tmp/ticker_data_new.json 2>/tmp/ticker_error.log
    
    if [ $? -eq 0 ] && [ -s /tmp/ticker_data_new.json ]; then
        # Validate JSON
        if python3 -m json.tool /tmp/ticker_data_new.json > /dev/null 2>&1; then
            # Check if stores_total is greater than 0
            TOTAL=$(python3 -c "import json; data = json.load(open('/tmp/ticker_data_new.json')); print(data.get('stores_total', 0))" 2>/dev/null)
            
            # Use Python for numeric comparison (bc might not be installed)
            if python3 -c "exit(0 if float('$TOTAL' or 0) > 0 else 1)" 2>/dev/null; then
                # Success! Move to web directory
                mv /tmp/ticker_data_new.json data.json
                cp data.json ticker-data.js
                echo "[$(date)] Ticker refreshed successfully - Total: \$$TOTAL"
                SUCCESS=1
            else
                echo "[$(date)] WARNING: Generated data has zero total (attempt $((RETRY_COUNT + 1))/$MAX_RETRIES)"
                
                # If zero total, try to get last known good data
                if [ $RETRY_COUNT -eq $((MAX_RETRIES - 1)) ]; then
                    # Last attempt - use fallback query
                    echo "[$(date)] Attempting direct database query fallback"
                    python3 << 'EOF' > /tmp/ticker_data_fallback.json
import json
import subprocess
import datetime

try:
    # Direct query to get today's sales
    result = subprocess.run([
        '/var/www/vhosts/socre8ive.com/httpdocs/dev/dbquery.sh',
        """SELECT 
            COALESCE(SUM(subtotal), 0) as total,
            COUNT(*) as order_count
        FROM shopify_orders 
        WHERE DATE(created_at) = CURDATE()
        AND financial_status = 'paid'"""
    ], capture_output=True, text=True)
    
    if result.returncode == 0:
        lines = result.stdout.strip().split('\n')
        if len(lines) > 1:
            # Parse the result
            parts = lines[1].split('\t')
            if len(parts) >= 2:
                total = float(parts[0])
                count = int(parts[1])
                
                if total > 0:
                    # Create minimal valid ticker data
                    data = {
                        "stores_total": total,
                        "order_count": count,
                        "timestamp": datetime.datetime.now().isoformat(),
                        "message": "Fallback data - direct query",
                        "stores": []
                    }
                    print(json.dumps(data))
except:
    pass
EOF
                    if [ -s /tmp/ticker_data_fallback.json ]; then
                        FALLBACK_TOTAL=$(python3 -c "import json; data = json.load(open('/tmp/ticker_data_fallback.json')); print(data.get('stores_total', 0))" 2>/dev/null)
                        if python3 -c "exit(0 if float('$FALLBACK_TOTAL' or 0) > 0 else 1)" 2>/dev/null; then
                            mv /tmp/ticker_data_fallback.json data.json
                            cp data.json ticker-data.js
                            echo "[$(date)] Ticker updated with FALLBACK data - Total: \$$FALLBACK_TOTAL"
                            send_alert "Ticker using fallback data due to main script failure"
                            SUCCESS=1
                        fi
                    fi
                fi
            fi
        fi
    fi
    
    RETRY_COUNT=$((RETRY_COUNT + 1))
    
    if [ $SUCCESS -eq 0 ] && [ $RETRY_COUNT -lt $MAX_RETRIES ]; then
        echo "[$(date)] Retrying in 5 seconds..."
        sleep 5
    fi
done

# If still failed after all retries
if [ $SUCCESS -eq 0 ]; then
    send_alert "TICKER DOWN - All refresh attempts failed after $MAX_RETRIES tries"
    echo "[$(date)] CRITICAL: Ticker refresh failed completely"
    
    # Last resort - keep existing data if it's less than 1 hour old
    if [ -f data.json ]; then
        FILE_AGE=$(($(date +%s) - $(date +%s -r data.json)))
        if [ $FILE_AGE -lt 3600 ]; then
            echo "[$(date)] Keeping existing data (${FILE_AGE}s old)"
        else
            echo "[$(date)] Existing data too old (${FILE_AGE}s)"
        fi
    fi
    exit 1
fi

exit 0