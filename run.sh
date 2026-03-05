#!/bin/bash
# MOUTH Launch Script
# Single entry point — delegates to MOUTH.app or runs inline

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT=8662
PID_FILE="$HOME/.mywhisper/mywhisper.pid"
MOUTH_APP="$HOME/Applications/MOUTH.app"

# --stop: kill everything
if [ "${1:-}" = "--stop" ]; then
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        kill "$PID" 2>/dev/null && echo "Stopped launcher (PID $PID)"
        rm -f "$PID_FILE"
    fi
    pkill -f "src.service.app_service" 2>/dev/null
    pkill -f "src.ui.tray_standalone" 2>/dev/null
    pkill -f "streamlit.*$PORT" 2>/dev/null
    lsof -ti :$PORT | xargs kill 2>/dev/null
    echo "All services stopped"
    exit 0
fi

if [ "${1:-}" = "--help" ]; then
    echo "Usage: ./run.sh [options]"
    echo ""
    echo "Options:"
    echo "  --stop    Stop all running services"
    echo "  --help    Show this help"
    echo ""
    echo "Default: Launch MOUTH (dictation service + Streamlit + tray icon)"
    echo ""
    echo "Controls:"
    echo "  Hold Ctrl+Option    Start dictation (release to transcribe)"
    echo "  Cmd+1..5            Quick-paste favorite transcripts"
    echo "  Web UI              http://localhost:$PORT"
    exit 0
fi

# Kill any existing instance first
if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE")
    if kill -0 "$OLD_PID" 2>/dev/null; then
        echo "Stopping existing instance (PID $OLD_PID)..."
        kill "$OLD_PID" 2>/dev/null
        sleep 2
    fi
fi
pkill -f "src.service.app_service" 2>/dev/null
pkill -f "src.ui.tray_standalone" 2>/dev/null
pkill -f "streamlit.*$PORT" 2>/dev/null
lsof -ti :$PORT | xargs kill 2>/dev/null
sleep 1

# Launch via MOUTH.app if available (proper GUI session, tray icon)
if [ -d "$MOUTH_APP" ]; then
    echo "Launching MOUTH.app..."
    open "$MOUTH_APP"
    sleep 3
    echo "MOUTH is running. Use './run.sh --stop' to stop."
    echo "Web UI: http://localhost:$PORT"
else
    echo "MOUTH.app not found at $MOUTH_APP"
    echo "Falling back to direct launch..."

    cd "$SCRIPT_DIR"
    export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
    export PYTHONPATH="$SCRIPT_DIR:${PYTHONPATH:-}"

    VENV="$SCRIPT_DIR/.venv/bin/python"
    echo $$ > "$PID_FILE"

    cleanup() {
        kill $SERVICE_PID $UI_PID 2>/dev/null
        rm -f "$PID_FILE"
        exit 0
    }
    trap cleanup SIGINT SIGTERM EXIT

    "$VENV" -m src.service.app_service --no-overlay &
    SERVICE_PID=$!
    echo "Service PID: $SERVICE_PID"

    "$VENV" -m streamlit run src/ui/streamlit_app.py \
        --server.port $PORT --server.headless true \
        --browser.gatherUsageStats false &
    UI_PID=$!
    echo "Web UI: http://localhost:$PORT"

    echo ""
    echo "Press Ctrl+C to stop"
    wait
fi
