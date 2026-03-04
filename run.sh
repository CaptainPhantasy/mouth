#!/bin/bash
# My_Whisper Launch Script
# Starts the dictation service (push-to-talk + overlay) and/or Streamlit web UI

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT=8662
PID_FILE="$HOME/.mywhisper/mywhisper.pid"

# --- Volume mount guard (for launchd / external drive boot) ---
MAX_WAIT=60
WAITED=0
while [ ! -d "$SCRIPT_DIR" ] && [ $WAITED -lt $MAX_WAIT ]; do
    sleep 2
    WAITED=$((WAITED + 2))
done
if [ ! -d "$SCRIPT_DIR" ]; then
    echo "ERROR: $SCRIPT_DIR not available after ${MAX_WAIT}s — aborting"
    exit 1
fi

cd "$SCRIPT_DIR"

# Ensure PATH includes Homebrew
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

# Set PYTHONPATH to include project root
export PYTHONPATH="$SCRIPT_DIR:$PYTHONPATH"

# Activate virtual environment
source .venv/bin/activate

echo "🎤 My_Whisper Launcher"
echo "====================="
echo ""

# Ensure runtime directory exists
mkdir -p "$HOME/.mywhisper/logs"

# PIDs for cleanup
SERVICE_PID=""
UI_PID=""

# Cleanup function
cleanup() {
    if [ ! -z "$SERVICE_PID" ]; then
        kill $SERVICE_PID 2>/dev/null
    fi
    if [ ! -z "$UI_PID" ]; then
        kill $UI_PID 2>/dev/null
    fi
    rm -f "$PID_FILE"
    exit 0
}

trap cleanup SIGINT SIGTERM EXIT

# Parse arguments
MODE="all"
while [[ $# -gt 0 ]]; do
    case $1 in
        --service|-s)
            MODE="service"
            shift
            ;;
        --ui)
            MODE="ui"
            shift
            ;;
        --no-overlay)
            NO_OVERLAY="--no-overlay"
            shift
            ;;
        --stop)
            if [ -f "$PID_FILE" ]; then
                PID=$(cat "$PID_FILE")
                kill "$PID" 2>/dev/null && echo "Stopped My_Whisper (PID $PID)"
                rm -f "$PID_FILE"
            fi
            pkill -f "python -m src.service.app_service" 2>/dev/null
            pkill -f "streamlit run.*streamlit_app" 2>/dev/null
            echo "All services stopped"
            exit 0
            ;;
        --help)
            echo "Usage: ./run.sh [options]"
            echo ""
            echo "Options:"
            echo "  --service, -s       Run dictation service only (push-to-talk + overlay)"
            echo "  --ui                Run Streamlit web UI only"
            echo "  --no-overlay        Disable overlay window (with --service)"
            echo "  --stop              Stop all running services"
            echo "  --help              Show this help"
            echo ""
            echo "Default: Run both service and UI on port $PORT"
            echo ""
            echo "Commands:"
            echo "  Hold Ctrl+Option    Start dictation (release to transcribe)"
            echo "  Cmd+1..5            Quick-paste favorite transcripts"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Write PID file (parent shell PID — cleanup kills children)
echo $$ > "$PID_FILE"

# Start dictation service
if [ "$MODE" = "service" ] || [ "$MODE" = "all" ]; then
    echo "Starting dictation service..."
    PYTHONPATH=. python -m src.service.app_service $NO_OVERLAY &
    SERVICE_PID=$!
    echo "Service PID: $SERVICE_PID"
fi

# Start Streamlit UI
if [ "$MODE" = "ui" ] || [ "$MODE" = "all" ]; then
    echo "Starting Streamlit UI..."
    echo "🌐 Open http://localhost:$PORT in your browser"
    PYTHONPATH=. streamlit run src/ui/streamlit_app.py --server.port $PORT --server.headless true --browser.gatherUsageStats false &
    UI_PID=$!
fi

echo ""
echo "Press Ctrl+C to stop"
echo ""

# Wait for processes
wait
