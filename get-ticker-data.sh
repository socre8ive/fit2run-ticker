#!/bin/bash

# Output JSON headers
echo "Content-Type: application/json"
echo "Access-Control-Allow-Origin: *"
echo "Access-Control-Allow-Methods: GET"
echo "Access-Control-Allow-Headers: Content-Type"
echo ""

# Change to script directory
cd /var/www/vhosts/socre8ive.com/httpdocs/dev

# Get today's store sales data
QUERY="USE sales_data; SELECT CONCAT('{\"store_name\":\"', UPPER(fulfillment_location_name), '\",\"total_sales\":', IFNULL(SUM(CAST(REPLACE(REPLACE(total_sales, '\$', ''), ',', '') AS DECIMAL(10,2))), 0), ',\"total_orders\":', COUNT(*), '}') as json_data FROM shopify_orders WHERE DATE(created_at) = CURDATE() AND fulfillment_location_name IS NOT NULL AND fulfillment_location_name != 'ONLINE' AND fulfillment_location_name != '' AND fulfillment_location_name != 'null' AND total_sales IS NOT NULL AND total_sales != '' GROUP BY fulfillment_location_name ORDER BY SUM(CAST(REPLACE(REPLACE(total_sales, '\$', ''), ',', '') AS DECIMAL(10,2))) DESC;"

# Execute query and format as JSON
STORE_DATA=$(./dbquery.sh "$QUERY" 2>/dev/null | grep -E '^{' | head -20)

# If no data for today, try yesterday
if [ -z "$STORE_DATA" ]; then
    QUERY_YESTERDAY="USE sales_data; SELECT CONCAT('{\"store_name\":\"', UPPER(fulfillment_location_name), '\",\"total_sales\":', IFNULL(SUM(CAST(REPLACE(REPLACE(total_sales, '\$', ''), ',', '') AS DECIMAL(10,2))), 0), ',\"total_orders\":', COUNT(*), '}') as json_data FROM shopify_orders WHERE DATE(created_at) = DATE_SUB(CURDATE(), INTERVAL 1 DAY) AND fulfillment_location_name IS NOT NULL AND fulfillment_location_name != 'ONLINE' AND fulfillment_location_name != '' AND fulfillment_location_name != 'null' AND total_sales IS NOT NULL AND total_sales != '' GROUP BY fulfillment_location_name ORDER BY SUM(CAST(REPLACE(REPLACE(total_sales, '\$', ''), ',', '') AS DECIMAL(10,2))) DESC;"
    STORE_DATA=$(./dbquery.sh "$QUERY_YESTERDAY" 2>/dev/null | grep -E '^{' | head -20)
fi

# Get forecast data
FORECAST_QUERY="USE sales_data; SELECT CONCAT('\"', UPPER(location_name), '\":', daily_target) as forecast_data FROM forecast WHERE MONTH(forecast_date) = MONTH(CURDATE()) AND YEAR(forecast_date) = YEAR(CURDATE()) GROUP BY location_name;"
FORECAST_DATA=$(./dbquery.sh "$FORECAST_QUERY" 2>/dev/null | grep -E '^"' | head -20)

# Build JSON response
echo "{"
echo "\"success\": true,"
echo "\"stores\": ["

# Output store data
if [ -n "$STORE_DATA" ]; then
    echo "$STORE_DATA" | sed '$!s/$/,/'
fi

echo "],"
echo "\"forecasts\": {"

# Output forecast data  
if [ -n "$FORECAST_DATA" ]; then
    echo "$FORECAST_DATA" | sed '$!s/$/,/'
fi

echo "},"
echo "\"timestamp\": \"$(date -Iseconds)\""
echo "}"