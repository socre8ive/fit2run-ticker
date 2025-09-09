# Ticker.Fit2Run.com Development Environment

## Overview
Separate development environment for the Fit2Run ticker system. This allows us to work on ticker improvements without affecting the production ticker.

## Development Setup

### Start Development Server (Hot-Reload)
```bash
cd /var/www/vhosts/ticker.fit2run.com/httpdocs/
python3 dev-server.py
```

This will start a development server on port 8080 with:
- ✅ Hot-reload (no caching, fresh files on each request)
- ✅ PHP execution support
- ✅ Python CGI support
- ✅ Static file serving

### Access Points
- **Main Ticker**: http://localhost:8080/stock-ticker.html
- **API Endpoint**: http://localhost:8080/ticker-api.php
- **Data Script**: http://localhost:8080/ticker-data.py

### File Structure
```
/var/www/vhosts/ticker.fit2run.com/httpdocs/
├── stock-ticker.html          # Main ticker display
├── ticker-api.php             # API endpoint
├── ticker-data.py             # Data fetching script
├── ticker-data.js             # JavaScript utilities
├── refresh-ticker.sh          # Data refresh script
├── dbquery.sh                 # Database query utility
├── q                          # Quick query tool
├── dev-server.py              # Development server
└── README.md                  # This file
```

### Database Access
Uses the same database connection as the main system:
- **Database**: `sales_data`
- **User**: `fit2run`
- **Password**: `Fit2Run1!`

### Development Workflow
1. Start the dev server: `python3 dev-server.py`
2. Open ticker in browser: http://localhost:8080/stock-ticker.html
3. Edit files directly - changes are visible immediately
4. No build process needed - pure development environment

### Production Deployment
When ready to deploy changes:
1. Copy modified files to production ticker location
2. Test on actual ticker.fit2run.com domain
3. Update any server configurations as needed

## Notes
- This environment is completely separate from the existing ticker
- All existing ticker functionality has been copied over
- Hot-reload works by disabling caching and serving fresh files
- PHP and Python scripts execute server-side as expected