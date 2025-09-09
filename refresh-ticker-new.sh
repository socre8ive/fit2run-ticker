#!/bin/bash
cd /var/www/vhosts/socre8ive.com/httpdocs/dev
python3 ticker-data.py | tail -n +5 > data.json 2>> logs/fit2run_analytics.log