#!/usr/bin/env python3
"""
Development server with hot-reload for ticker.fit2run.com
"""
import http.server
import socketserver
import os
import subprocess
from pathlib import Path

class TickerHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Add headers to prevent caching during development
        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()
    
    def do_GET(self):
        # Handle PHP files
        if self.path.endswith('.php'):
            try:
                # Execute PHP file
                result = subprocess.run(
                    ['php', f'.{self.path}'], 
                    capture_output=True, 
                    text=True,
                    cwd=os.getcwd()
                )
                
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                self.wfile.write(result.stdout.encode())
                return
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                self.wfile.write(f"PHP Error: {str(e)}".encode())
                return
        
        # Handle Python CGI files
        if self.path.endswith('.py') or self.path.endswith('.cgi'):
            try:
                # Execute Python file
                result = subprocess.run(
                    ['python3', f'.{self.path}'], 
                    capture_output=True, 
                    text=True,
                    cwd=os.getcwd()
                )
                
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                self.wfile.write(result.stdout.encode())
                return
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                self.wfile.write(f"Python Error: {str(e)}".encode())
                return
        
        # Default to serving static files
        super().do_GET()

def start_dev_server(port=8080):
    os.chdir('/var/www/vhosts/ticker.fit2run.com/httpdocs/')
    
    with socketserver.TCPServer(("", port), TickerHTTPRequestHandler) as httpd:
        print(f"🚀 Ticker Development Server running on http://localhost:{port}")
        print("📁 Serving from: /var/www/vhosts/ticker.fit2run.com/httpdocs/")
        print("🔄 Hot-reload enabled - files will be served fresh on each request")
        print("📊 Main ticker: http://localhost:{}/stock-ticker.html".format(port))
        print("🛠️  API endpoint: http://localhost:{}/ticker-api.php".format(port))
        print("\nPress Ctrl+C to stop the server")
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n👋 Development server stopped")

if __name__ == "__main__":
    start_dev_server()