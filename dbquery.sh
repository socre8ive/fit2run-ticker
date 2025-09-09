#!/bin/bash
# Database query wrapper using Node.js (since mysql CLI doesn't work properly)
# Usage: ./dbquery.sh "SQL QUERY HERE"
# Example: ./dbquery.sh "SELECT COUNT(*) FROM shopify_orders;"

if [ $# -eq 0 ]; then
    echo "Usage: $0 \"SQL_QUERY\""
    echo "Example: $0 \"SELECT COUNT(*) FROM shopify_orders;\""
    exit 1
fi

# Remove any "USE sales_data;" prefix since we're already connected to that database
QUERY=$(echo "$1" | sed 's/^USE sales_data;//i' | sed 's/^USE sales_data ;//i')

cd /var/www/vhosts/socre8ive.com/httpdocs/dashboard
node -e "
const mysql = require('mysql2/promise');

async function runQuery() {
  const connection = await mysql.createConnection({
    host: 'localhost',
    user: 'fit2run',
    password: 'Fit2Run1!',
    database: 'sales_data'
  });

  try {
    const [results] = await connection.execute(\`$QUERY\`);
    
    if (Array.isArray(results)) {
      if (results.length === 0) {
        console.log('No results found');
      } else {
        console.table(results);
      }
    } else {
      console.log(results);
    }
  } catch (error) {
    console.error('Error:', error.message);
  } finally {
    await connection.end();
  }
}

runQuery();
"