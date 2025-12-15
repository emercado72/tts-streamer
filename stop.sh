#!/bin/bash

PID_FILE="server.pid"

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if ps -p "$PID" > /dev/null; then
        echo "🛑 Stopping server (PID $PID)..."
        kill "$PID"
        rm "$PID_FILE"
        echo "✅ Server stopped."
    else
        echo "⚠️  Server process $PID not found. Cleaning up PID file."
        rm "$PID_FILE"
    fi
else
    echo "⚠️  No PID file found."
    
    # Fallback: Search for the process manually
    echo "🔍 Searching for running instances..."
    PIDS=$(pgrep -f "python web_interface.py")
    
    if [ -n "$PIDS" ]; then
        echo "Found running instances: $PIDS"
        kill $PIDS
        echo "✅ Killed found instances."
    else
        echo "No running server found."
    fi
fi
