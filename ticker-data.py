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
    
    # Query for today's sales by store  
    store_query = f"""USE sales_data;
        SELECT 
            location,
            COUNT(*) as total_orders,
            SUM(total) as total_sales
        FROM shopify_orders 
        WHERE DATE(created_at) = '{today}'
            AND location IS NOT NULL
            AND location != ''
            AND location != 'oldstpete'
            AND total IS NOT NULL
        GROUP BY location
        ORDER BY total_sales DESC;"""
    
    # Execute query for today
    result = run_query(store_query)
    stores_data = []
    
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
    
    # Get highest single sale for today (prioritize today's data)
    highest_sale = {}
    try:
        # First try today's highest sale regardless of employee data (exclude ECOM)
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
            ORDER BY total DESC 
            LIMIT 1;"""
        
        result = run_query(sale_query)
        if result and result.strip():
            parts = result.split('\t')
            if len(parts) >= 3:
                # Try to resolve employee name from staff ID or use existing name
                associate_name = ''
                if len(parts) > 3 and parts[3] and parts[3] != 'NULL':
                    # Check if it's a staff ID (numeric) or already a name
                    employee_field = parts[3]
                    if employee_field.isdigit():
                        # It's a staff ID, try to resolve to name
                        staff_query = f"""USE sales_data;
                            SELECT full_name 
                            FROM staff_members 
                            WHERE original_shopify_id = '{employee_field}' 
                            LIMIT 1;"""
                        staff_result = run_query(staff_query)
                        if staff_result and staff_result.strip():
                            associate_name = staff_result.strip()
                        else:
                            # Staff ID not in mapping, leave empty for now
                            associate_name = ''
                    else:
                        # It's already a name (from old imports)
                        associate_name = employee_field
                
                store_name = parts[2].upper()
                # Map unknown location to ECOM for better display
                if store_name == 'UNKNOWN':
                    store_name = 'ECOM'
                
                highest_sale = {
                    'amount': float(parts[1]),
                    'store': store_name,
                    'associate': associate_name
                }
    except:
        pass
    
    # Get top 10 employees by daily sales (excluding ECOM)
    employee_leaderboard = []
    try:
        employee_query = f"""USE sales_data;
            SELECT 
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
        # ONLY show today's employee data - NO fallback to previous days
        if result:
            lines = result.split('\n')
            for line in lines:
                if line.strip():
                    parts = line.split('\t')
                    if len(parts) >= 4:
                        employee_leaderboard.append({
                            'employee_name': parts[0],
                            'location': parts[1].upper(),
                            'daily_sales': float(parts[2]),
                            'order_count': int(parts[3])
                        })
    except:
        pass
    
    # Get store MVPs (top employee per store)
    store_mvps = {}
    try:
        mvp_query = f"""USE sales_data;
            SELECT 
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
        # ONLY show today's MVP data - NO fallback to previous days
        if result:
            lines = result.split('\n')
            current_store_mvps = {}
            for line in lines:
                if line.strip():
                    parts = line.split('\t')
                    if len(parts) >= 3:
                        location = parts[0].upper()
                        if location not in current_store_mvps:
                            current_store_mvps[location] = {
                                'employee_name': parts[1],
                                'location': location,
                                'daily_sales': float(parts[2])
                            }
            store_mvps = current_store_mvps
    except:
        pass
    
    # Calculate summary totals
    stores_total = sum(store['total_sales'] for store in stores_list if store['store_name'] != 'ECOM')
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