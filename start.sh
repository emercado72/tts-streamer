#!/bin/bash

# Configuration
VENV_DIR=".venv"
LOG_FILE="server.log"
PID_FILE="server.pid"
PORT=8080

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# 1. Check/Create Virtual Environment
if [ ! -d "$VENV_DIR" ]; then
    echo "📦 Virtual environment not found. Creating..."
    python3 -m venv "$VENV_DIR"
    
    echo "⬇️  Installing dependencies..."
    "$VENV_DIR/bin/pip" install --upgrade pip
    
    # Prefer lock file, fall back to txt
    if [ -f "requirements.lock" ]; then
        "$VENV_DIR/bin/pip" install -r requirements.lock
    else
        "$VENV_DIR/bin/pip" install -r requirements.txt
    fi
    
    echo "⬇️  Downloading spaCy model..."
    "$VENV_DIR/bin/python" -m spacy download en_core_web_sm
fi

# 2. Check if server is already running
if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE")
    if ps -p "$OLD_PID" > /dev/null; then
        echo "⚠️  Server is already running with PID $OLD_PID"
        echo "   URL: http://localhost:$PORT"
        exit 1
    else
        echo "🧹 Found stale PID file. Cleaning up..."
        rm "$PID_FILE"
    fi
fi

# 3. Start server in background
echo "🚀 Starting server..."
nohup "$VENV_DIR/bin/python" web_interface.py > "$LOG_FILE" 2>&1 &
PID=$!
echo "$PID" > "$PID_FILE"

# 4. Wait a moment to check if it crashed immediately
sleep 2
if ps -p "$PID" > /dev/null; then
    echo "✅ Server started successfully!"
    echo "   PID: $PID"
    echo "   URL: http://localhost:$PORT"
    echo "   Logs: $LOG_FILE"
    echo "   To stop: ./stop.sh"
else
    echo "❌ Server failed to start. Check $LOG_FILE for details."
    cat "$LOG_FILE"
    rm "$PID_FILE"
    exit 1
fi
