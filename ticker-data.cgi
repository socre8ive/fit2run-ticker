#!/usr/bin/env python3

import cgi
import json
import sys
import os
from datetime import datetime, date, timedelta

print("Content-Type: application/json")
print("Access-Control-Allow-Origin: *")
print("Access-Control-Allow-Methods: GET")
print("Access-Control-Allow-Headers: Content-Type")
print()

try:
    import pymysql
    
    # Database connection
    connection = pymysql.connect(
        host='localhost',
        user='fit2run',
        password='Fit2Run1!',
        database='sales_data',
        charset='utf8mb4'
    )
    
    with connection.cursor(pymysql.cursors.DictCursor) as cursor:
        # Get today's date
        today = date.today()
        
        # Query for store sales
        store_query = """
            SELECT 
                fulfillment_location_name as store_name,
                COUNT(*) as total_orders,
                SUM(CAST(REPLACE(REPLACE(total_sales, '$', ''), ',', '') AS DECIMAL(10,2))) as total_sales
            FROM shopify_orders 
            WHERE DATE(created_at) = %s
                AND fulfillment_location_name IS NOT NULL
                AND fulfillment_location_name != 'ONLINE'
                AND fulfillment_location_name != ''
                AND fulfillment_location_name != 'null'
                AND total_sales IS NOT NULL
                AND total_sales != ''
            GROUP BY fulfillment_location_name
            ORDER BY total_sales DESC
        """
        
        cursor.execute(store_query, (today,))
        stores = cursor.fetchall()
        
        # If no data for today, try recent days
        if not stores:
            for days_back in range(1, 8):
                check_date = today - timedelta(days=days_back)
                cursor.execute(store_query, (check_date,))
                stores = cursor.fetchall()
                if stores:
                    break
        
        # Get forecast data
        forecast_query = """
            SELECT 
                location_name,
                daily_target
            FROM forecast 
            WHERE MONTH(forecast_date) = MONTH(CURDATE()) 
                AND YEAR(forecast_date) = YEAR(CURDATE())
            GROUP BY location_name
        """
        
        cursor.execute(forecast_query)
        forecast_results = cursor.fetchall()
        
        # Format data
        forecasts = {}
        for forecast in forecast_results:
            forecasts[forecast['location_name'].upper()] = float(forecast['daily_target'])
        
        stores_list = []
        for store in stores:
            stores_list.append({
                'store_name': store['store_name'].upper(),
                'total_sales': float(store['total_sales'] or 0),
                'total_orders': int(store['total_orders'] or 0)
            })
        
        response = {
            'success': True,
            'stores': stores_list,
            'forecasts': forecasts,
            'date': str(today),
            'timestamp': datetime.now().isoformat()
        }
        
    connection.close()
    
except Exception as e:
    response = {
        'success': False,
        'error': str(e),
        'timestamp': datetime.now().isoformat()
    }

print(json.dumps(response))