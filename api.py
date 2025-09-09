#!/usr/bin/env python3
"""
Simple API endpoint to serve ticker data as JSON
Replacement for PHP API to avoid PHP-FPM setup
"""
import json
import os
import sys

# Set content type header
print("Content-Type: application/json")
print("Access-Control-Allow-Origin: *")  
print("Cache-Control: no-cache, no-store, must-revalidate")
print("Pragma: no-cache")
print("Expires: 0")
print()  # Empty line required after headers

try:
    # Read the data.json file
    data_file = os.path.join(os.path.dirname(__file__), 'data.json')
    
    if os.path.exists(data_file):
        with open(data_file, 'r') as f:
            data = f.read()
        print(data)
    else:
        error_response = {
            'success': False, 
            'error': 'Data file not found',
            'path': data_file
        }
        print(json.dumps(error_response))
        
except Exception as e:
    error_response = {
        'success': False, 
        'error': str(e)
    }
    print(json.dumps(error_response))