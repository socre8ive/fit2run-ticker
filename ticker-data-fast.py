#!/usr/bin/env python3

import json
import sys
import os
import mysql.connector
from datetime import datetime, date, timedelta
import pytz

def get_eastern_time():
    """Get current time in Eastern timezone (ET/EST/EDT)"""
    eastern = pytz.timezone('US/Eastern')
    return datetime.now(eastern)

try:
    # Get today's date
    today = date.today()
    
    # Create database connection
    conn = mysql.connector.connect(
        host='localhost',
        user='fit2run',
        password='Fit2Run1!',
        database='sales_data'
    )
    cursor = conn.cursor()
    
    # Query for today's sales by store  
    store_query = f"""
        SELECT 
            location,
            COUNT(*) as total_orders,
            SUM(total) as total_sales
        FROM shopify_orders 
        WHERE DATE(created_at) = %s
            AND location IS NOT NULL
            AND location != ''
            AND location != 'oldstpete'
            AND total IS NOT NULL
        GROUP BY location
        ORDER BY total_sales DESC"""
    
    cursor.execute(store_query, (today,))
    stores_data = []
    
    for row in cursor.fetchall():
        store_name = row[0]
        # Map unknown location to ECOM for better display
        if store_name == 'unknown':
            store_name = 'ECOM'
        stores_data.append({
            'store_name': store_name,
            'total_orders': int(row[1]),
            'total_sales': float(row[2])
        })
    
    # If no data for today, try recent days
    if not stores_data:
        for days_back in range(1, 8):  # Try up to 7 days back
            check_date = today - timedelta(days=days_back)
            cursor.execute(store_query, (check_date,))
            
            for row in cursor.fetchall():
                store_name = row[0]
                # Map unknown location to ECOM for better display
                if store_name == 'unknown':
                    store_name = 'ECOM'
                stores_data.append({
                    'store_name': store_name,
                    'total_orders': int(row[1]),
                    'total_sales': float(row[2])
                })
            if stores_data:
                break
    
    # Get budget/target data for goals from forecast_budget_readonly table
    forecast_query = """
        SELECT 
            location_name,
            plan_2025 as daily_target
        FROM forecast_budget_readonly 
        WHERE forecast_date = CURDATE()
            AND plan_2025 IS NOT NULL"""
    
    cursor.execute(forecast_query)
    forecasts = {}
    for row in cursor.fetchall():
        forecasts[row[0].upper()] = float(row[1])
    
    # Format store data and consolidate duplicates
    stores_dict = {}
    for store in stores_data:
        store_name = str(store['store_name']).upper()
        total_sales = float(store['total_sales'] or 0)
        total_orders = int(store['total_orders'] or 0)
        
        if store_name in stores_dict:
            # Consolidate duplicate stores
            stores_dict[store_name]['total_sales'] += total_sales
            stores_dict[store_name]['total_orders'] += total_orders
        else:
            stores_dict[store_name] = {
                'store_name': store_name,
                'total_sales': total_sales,
                'total_orders': total_orders
            }
    
    # Convert back to list, sorted by sales
    stores_list = sorted(stores_dict.values(), key=lambda x: x['total_sales'], reverse=True)
    
    # Get highest single sale for today
    sale_query = """
        SELECT 
            name, 
            total, 
            location, 
            employee
        FROM shopify_orders 
        WHERE DATE(created_at) = %s
          AND total IS NOT NULL
          AND location IS NOT NULL 
          AND location != 'oldstpete'
          AND location != 'ecom'
          AND location != 'unknown'
          AND employee IS NOT NULL 
          AND employee != '' 
          AND employee != 'NULL'
          AND employee NOT REGEXP '^[0-9]+$'
        ORDER BY total DESC 
        LIMIT 1"""
    
    cursor.execute(sale_query, (today,))
    highest_sale = {}
    sale_row = cursor.fetchone()
    if sale_row:
        store_name = sale_row[2].upper()
        associate_name = sale_row[3] if sale_row[3] else ''
        
        highest_sale = {
            'amount': float(sale_row[1]),
            'store': store_name,
            'associate': associate_name
        }
    
    # Get top 10 employees by daily sales (simplified - no JOIN needed)
    employee_query = """
        SELECT 
            employee as employee_name,
            location,
            SUM(total) as daily_sales,
            COUNT(*) as order_count
        FROM shopify_orders
        WHERE DATE(created_at) = %s
          AND total IS NOT NULL 
          AND location IS NOT NULL
          AND location != 'oldstpete'
          AND location != 'ecom'
          AND location != 'unknown'
          AND employee IS NOT NULL 
          AND employee != '' 
          AND employee != 'NULL'
          AND employee NOT REGEXP '^[0-9]+$'
        GROUP BY employee, location
        ORDER BY daily_sales DESC 
        LIMIT 10"""
    
    cursor.execute(employee_query, (today,))
    employee_leaderboard = []
    for row in cursor.fetchall():
        employee_leaderboard.append({
            'employee_name': row[0],
            'location': row[1].upper(),
            'daily_sales': float(row[2]),
            'order_count': int(row[3])
        })
    
    # Get store MVPs (top employee per store)
    mvp_query = """
        SELECT 
            location,
            employee as employee_name,
            SUM(total) as daily_sales
        FROM shopify_orders
        WHERE DATE(created_at) = %s
          AND total IS NOT NULL 
          AND location IS NOT NULL
          AND location != 'oldstpete'  
          AND location != 'ecom'
          AND location != 'unknown'
          AND employee IS NOT NULL 
          AND employee != '' 
          AND employee != 'NULL'
          AND employee NOT REGEXP '^[0-9]+$'
        GROUP BY location, employee
        ORDER BY location, daily_sales DESC"""
    
    cursor.execute(mvp_query, (today,))
    store_mvps = {}
    for row in cursor.fetchall():
        location = row[0].upper()
        if location not in store_mvps:
            store_mvps[location] = {
                'employee_name': row[1],
                'location': location,
                'daily_sales': float(row[2])
            }
    
    # Close database connection
    cursor.close()
    conn.close()
    
    # Create response
    response = {
        'success': True,
        'stores': stores_list,
        'forecasts': forecasts,
        'highest_sale': highest_sale,
        'employee_leaderboard': employee_leaderboard,
        'store_mvps': store_mvps,
        'date': str(today),
        'timestamp': get_eastern_time().isoformat()
    }
    
except Exception as e:
    response = {
        'success': False,
        'error': str(e),
        'timestamp': get_eastern_time().isoformat()
    }

# Check if output is being redirected to a file (for data.json generation)
# If stdout is a terminal, output headers for CGI; if redirected to file, skip headers
if sys.stdout.isatty():
    # Running in terminal - output headers for CGI
    print("Content-Type: application/json")
    print("Access-Control-Allow-Origin: *") 
    print("Access-Control-Allow-Methods: GET")
    print("Access-Control-Allow-Headers: Content-Type")
    print()
# If redirected to file (isatty() = False), skip headers to create valid JSON

# Always output the JSON
print(json.dumps(response, indent=2))