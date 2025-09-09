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
    """Execute SQL query using the working dbquery.sh method"""
    try:
        # Use the working dbquery.sh script from dev directory
        cmd = ['/var/www/vhosts/socre8ive.com/httpdocs/dev/dbquery.sh', query]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            return None
    except Exception:
        return None

def parse_table_output(output):
    """Parse the console.table output from dbquery.sh"""
    lines = output.split('\n')
    data = []
    
    # Find data rows (those with numbers in first column)
    for line in lines:
        if '│' in line and not line.startswith('┌') and not line.startswith('├') and not line.startswith('└'):
            parts = [part.strip().strip("'") for part in line.split('│')]
            # Check if this is a data row (has numeric index in first position after splitting)
            if len(parts) >= 4 and parts[1].strip().isdigit():
                # Skip index column, return the actual data columns
                data.append([parts[i].strip().strip("'") for i in range(2, len(parts)) if parts[i].strip()])
    
    return data

try:
    
    # Get today's date
    today = date.today()
    
    # Query for today's sales by store  
    store_query = f"""SELECT 
            COALESCE(location, 'ONLINE') as location,
            COUNT(*) as total_orders,
            SUM(total) as total_sales
        FROM shopify_orders 
        WHERE DATE(created_at) = '{today}'
            AND location != 'oldstpete'
            AND total IS NOT NULL
        GROUP BY COALESCE(location, 'ONLINE')
        ORDER BY total_sales DESC;"""
    
    # Execute query for today
    result = run_query(store_query)
    stores_data = []
    
    if result:
        data_rows = parse_table_output(result)
        for row in data_rows:
            if len(row) >= 3:
                store_name = row[0]
                # Map unknown location to ECOM for better display
                if store_name == 'unknown':
                    store_name = 'ECOM'
                stores_data.append({
                    'store_name': store_name,
                    'total_orders': int(float(row[1])),
                    'total_sales': float(row[2])
                })
    
    # No fallback - only show today's data
    
    # Get budget/target data for goals from forecast_budget_readonly table
    forecast_query = f"""SELECT 
            location_name,
            plan_2025 as daily_target
        FROM forecast_budget_readonly 
        WHERE forecast_date = CURDATE()
            AND plan_2025 IS NOT NULL;"""
    
    # Get forecast data
    forecasts = {}
    try:
        result = run_query(forecast_query)
        if result:
            data_rows = parse_table_output(result)
            for row in data_rows:
                if len(row) >= 2:
                    forecasts[row[0].upper()] = float(row[1])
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
    
    # Get highest single sale for today (prioritize today's data)
    highest_sale = {}
    try:
        # First try today's highest sale regardless of employee data (exclude ECOM)
        sale_query = f"""SELECT 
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
            ORDER BY total DESC 
            LIMIT 1;"""
        
        result = run_query(sale_query)
        if result:
            data_rows = parse_table_output(result)
            if data_rows and len(data_rows[0]) >= 3:
                row = data_rows[0]
                # Try to resolve employee name from staff ID or use existing name
                associate_name = ''
                if len(row) > 3 and row[3] and row[3] != 'NULL':
                    # Check if it's a staff ID (numeric) or already a name
                    employee_field = row[3]
                    if employee_field.isdigit():
                        # It's a staff ID, try to resolve to name
                        staff_query = f"""SELECT full_name 
                            FROM staff_members 
                            WHERE original_shopify_id = '{employee_field}' 
                            LIMIT 1;"""
                        staff_result = run_query(staff_query)
                        if staff_result:
                            staff_rows = parse_table_output(staff_result)
                            if staff_rows and len(staff_rows[0]) >= 1:
                                associate_name = staff_rows[0][0]
                        else:
                            # Staff ID not in mapping, leave empty for now
                            associate_name = ''
                    else:
                        # It's already a name (from old imports)
                        associate_name = employee_field
                
                store_name = row[2].upper()
                # Map unknown location to ECOM for better display
                if store_name == 'UNKNOWN':
                    store_name = 'ECOM'
                
                highest_sale = {
                    'amount': float(row[1]),
                    'store': store_name,
                    'associate': associate_name
                }
    except:
        pass
    
    # Get top 10 employees by daily sales (excluding ECOM) - use last 3 days if today is empty
    employee_leaderboard = []
    try:
        # Try today first
        employee_query = f"""SELECT 
                COALESCE(s.full_name, o.employee, 'Unknown') as employee_name,
                o.location,
                SUM(o.total) as daily_sales,
                COUNT(*) as order_count
            FROM shopify_orders o
            LEFT JOIN staff_members s ON (
                o.employee IS NOT NULL AND o.employee != '' AND o.employee != 'NULL' AND s.original_shopify_id = o.employee
            )
            WHERE DATE(o.created_at) = '{today}'
              AND o.total IS NOT NULL 
              AND o.location IS NOT NULL
              AND o.location != 'oldstpete'
              AND o.location != 'ecom'
              AND (o.employee IS NOT NULL AND o.employee != '' AND o.employee != 'NULL')
            GROUP BY o.employee, o.location, s.full_name
            ORDER BY daily_sales DESC 
            LIMIT 10;"""
        
        result = run_query(employee_query)
        # Only show today's data - no fallback to previous days
        if result and "No results found" not in result:
            data_rows = parse_table_output(result)
            for row in data_rows:
                if len(row) >= 4:
                    employee_leaderboard.append({
                        'employee_name': row[0],
                        'location': row[1].upper(),
                        'daily_sales': float(row[2]),
                        'order_count': int(float(row[3]))
                    })
    except:
        pass
    
    # Get store MVPs (top employee per store) - ONLY TODAY'S DATA
    store_mvps = {}
    try:
        mvp_query = f"""SELECT 
                o.location,
                COALESCE(s.full_name, o.employee, 'Unknown') as employee_name,
                SUM(o.total) as daily_sales
            FROM shopify_orders o
            LEFT JOIN staff_members s ON (
                o.employee IS NOT NULL AND o.employee != '' AND o.employee != 'NULL' AND s.original_shopify_id = o.employee
            )
            WHERE DATE(o.created_at) = '{today}'
              AND o.total IS NOT NULL 
              AND o.location IS NOT NULL
              AND o.location != 'oldstpete'  
              AND o.location != 'ecom'
              AND (o.employee IS NOT NULL AND o.employee != '' AND o.employee != 'NULL')
            GROUP BY o.location, o.employee, s.full_name
            ORDER BY o.location, daily_sales DESC;"""
        
        result = run_query(mvp_query)
        if result:
            data_rows = parse_table_output(result)
            current_store_mvps = {}
            for row in data_rows:
                if len(row) >= 3:
                    location = row[0].upper()
                    if location not in current_store_mvps:
                        current_store_mvps[location] = {
                            'employee_name': row[1],
                            'location': location,
                            'daily_sales': float(row[2])
                        }
            store_mvps = current_store_mvps
    except:
        pass
    
    # Calculate summary totals
    stores_total = sum(store['total_sales'] for store in stores_list)
    forecast_total = sum(forecasts.values())
    percent_to_goal = (stores_total / forecast_total * 100) if forecast_total > 0 else 0
    
    # Create response
    response = {
        'success': True,
        'stores': stores_list,
        'forecasts': forecasts,
        'highest_sale': highest_sale,
        'employee_leaderboard': employee_leaderboard,
        'store_mvps': store_mvps,
        'stores_total': stores_total,
        'forecast_total': forecast_total,
        'percent_to_goal': percent_to_goal,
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