#!/usr/bin/env python3

import json
import sys
import os
import subprocess
from datetime import datetime, date, timedelta
import pytz

def get_eastern_time():
    """Get current time in Eastern timezone (ET/EST/EDT)"""
    eastern = pytz.timezone('US/Eastern')
    return datetime.now(eastern)

def run_query(query):
    """Execute SQL query using mysql command line"""
    try:
        cmd = ['mysql', '-u', 'fit2run', '-pFit2Run1!', '-e', query, '-s', '-N']
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            return None
    except Exception:
        return None

try:
    
    # Get today's date
    today = date.today()
    
    # Single combined query to get all data at once - much faster!
    combined_query = f"""USE sales_data;
    SELECT 
        'store_sales' as query_type,
        location,
        COUNT(*) as total_orders,
        SUM(total) as total_sales,
        NULL as employee_name,
        NULL as daily_sales,
        NULL as order_count
    FROM shopify_orders 
    WHERE DATE(created_at) = '{today}'
        AND location IS NOT NULL
        AND location != ''
        AND location != 'oldstpete'
        AND total IS NOT NULL
    GROUP BY location

    UNION ALL

    SELECT 
        'employee_leaderboard' as query_type,
        location,
        NULL,
        NULL,
        employee as employee_name,
        SUM(total) as daily_sales,
        COUNT(*) as order_count
    FROM shopify_orders
    WHERE DATE(created_at) = '{today}'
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
    ORDER BY query_type, daily_sales DESC;"""
    
    # Execute combined query
    result = run_query(combined_query)
    
    stores_data = []
    employee_leaderboard = []
    store_mvps = {}
    
    if result:
        lines = result.split('\n')
        for line in lines:
            if line.strip():
                parts = line.split('\t')
                if len(parts) >= 7:
                    query_type = parts[0]
                    
                    if query_type == 'store_sales':
                        store_name = parts[1]
                        # Map unknown location to ECOM for better display
                        if store_name == 'unknown':
                            store_name = 'ECOM'
                        stores_data.append({
                            'store_name': store_name,
                            'total_orders': int(parts[2]) if parts[2] != 'NULL' else 0,
                            'total_sales': float(parts[3]) if parts[3] != 'NULL' else 0
                        })
                    
                    elif query_type == 'employee_leaderboard' and parts[5] != 'NULL':
                        location = parts[1].upper()
                        employee_name = parts[4] if parts[4] != 'NULL' else 'Unknown'
                        daily_sales = float(parts[5]) if parts[5] != 'NULL' else 0
                        order_count = int(parts[6]) if parts[6] != 'NULL' else 0
                        
                        # Add to leaderboard (limit to top 10 later)
                        if len(employee_leaderboard) < 10:
                            employee_leaderboard.append({
                                'employee_name': employee_name,
                                'location': location,
                                'daily_sales': daily_sales,
                                'order_count': order_count
                            })
                        
                        # Track store MVPs (top performer per store)
                        if location not in store_mvps or store_mvps[location]['daily_sales'] < daily_sales:
                            store_mvps[location] = {
                                'employee_name': employee_name,
                                'location': location,
                                'daily_sales': daily_sales
                            }
    
    # If no data for today, try recent days
    if not stores_data:
        for days_back in range(1, 8):  # Try up to 7 days back
            check_date = today - timedelta(days=days_back)
            query = f"""USE sales_data;
                SELECT 
                    location,
                    COUNT(*) as total_orders,
                    SUM(total) as total_sales
                FROM shopify_orders 
                WHERE DATE(created_at) = '{check_date}'
                    AND location IS NOT NULL
                    AND location != ''
                    AND location != 'oldstpete'
                    AND total IS NOT NULL
                GROUP BY location
                ORDER BY total_sales DESC;"""
            
            result = run_query(query)
            if result:
                lines = result.split('\n')
                for line in lines:
                    if line.strip():
                        parts = line.split('\t')
                        if len(parts) >= 3:
                            store_name = parts[0]
                            # Map unknown location to ECOM for better display
                            if store_name == 'unknown':
                                store_name = 'ECOM'
                            stores_data.append({
                                'store_name': store_name,
                                'total_orders': int(parts[1]),
                                'total_sales': float(parts[2])
                            })
                if stores_data:
                    break
    
    # Get budget/target data for goals from forecast_budget_readonly table
    forecast_query = f"""USE sales_data;
        SELECT 
            location_name,
            plan_2025 as daily_target
        FROM forecast_budget_readonly 
        WHERE forecast_date = CURDATE()
            AND plan_2025 IS NOT NULL;"""
    
    # Get forecast data (now all standardized)
    forecasts = {}
    try:
        result = run_query(forecast_query)
        if result:
            lines = result.split('\n')
            for line in lines:
                if line.strip():
                    parts = line.split('\t')
                    if len(parts) >= 2:
                        forecasts[parts[0].upper()] = float(parts[1])
    except:
        pass
    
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
    
    # Get highest single sale for today (simplified query)
    highest_sale = {}
    try:
        sale_query = f"""USE sales_data;
            SELECT 
                name, 
                total, 
                location, 
                employee
            FROM shopify_orders 
            WHERE DATE(created_at) = '{today}'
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
            LIMIT 1;"""
        
        result = run_query(sale_query)
        if result and result.strip():
            parts = result.split('\t')
            if len(parts) >= 4:
                store_name = parts[2].upper()
                associate_name = parts[3] if parts[3] and parts[3] != 'NULL' else ''
                
                highest_sale = {
                    'amount': float(parts[1]),
                    'store': store_name,
                    'associate': associate_name
                }
    except:
        pass
    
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