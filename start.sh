#!/usr/bin/env bash

# Start the background scheduler
echo "Starting scheduler..."
python scheduler.py &

# Start the Flask web server
echo "Starting web server..."
gunicorn app:app
