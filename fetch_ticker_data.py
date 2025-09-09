#!/usr/bin/env python3
import json
import mysql.connector
from datetime import datetime, date
import sys

try:
    # Database connection
    conn = mysql.connector.connect(
        host="localhost",
        user="fit2run",
        password="Fit2Run1!",
        database="sales_data"
    )
    cursor = conn.cursor(dictionary=True)
    
    # Get today's date
    today = date.today().strftime('%Y-%m-%d')
    
    # Get store sales for today
    store_query = """
        SELECT 
            fulfillment_location_name as store_name,
            COUNT(*) as total_orders,
            SUM(total) as total_sales
        FROM shopify_orders 
        WHERE DATE(created_at) = %s
            AND fulfillment_location_name IS NOT NULL
            AND fulfillment_location_name != 'ONLINE'
            AND fulfillment_location_name != ''
            AND fulfillment_location_name != 'null'
            AND total IS NOT NULL
            AND total > 0
        GROUP BY fulfillment_location_name
        ORDER BY total_sales DESC
    """
    
    cursor.execute(store_query, (today,))
    stores = cursor.fetchall()
    
    # Get forecast data for today specifically
    forecast_query = """
        SELECT 
            location_name,
            plan_2025 as daily_target
        FROM forecast 
        WHERE forecast_date = %s
    """
    
    cursor.execute(forecast_query, (today,))
    forecast_data = cursor.fetchall()
    
    # Format forecasts - uppercase the location names to match orders
    forecasts = {}
    for forecast in forecast_data:
        if forecast['daily_target'] is not None:
            forecasts[forecast['location_name'].upper()] = float(forecast['daily_target'])
    
    # Format stores
    formatted_stores = []
    for store in stores:
        formatted_stores.append({
            'store_name': store['store_name'].upper(),
            'total_sales': float(store['total_sales']),
            'total_orders': int(store['total_orders'])
        })
    
    # Create response
    response = {
        'success': True,
        'stores': formatted_stores,
        'forecasts': forecasts,
        'date': today,
        'timestamp': datetime.now().isoformat()
    }
    
    # Write to data.json
    with open('/var/www/vhosts/socre8ive.com/httpdocs/dev/data.json', 'w') as f:
        json.dump(response, f, indent=2)
    
    print(json.dumps(response))
    
    cursor.close()
    conn.close()
    
except Exception as e:
    error_response = {
        'success': False,
        'error': str(e),
        'timestamp': datetime.now().isoformat()
    }
    print(json.dumps(error_response))
    sys.exit(1)