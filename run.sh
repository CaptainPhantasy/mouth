#!/bin/bash
# My_Whisper Launch Script
# Starts the dictation service (push-to-talk + overlay) and/or Streamlit web UI

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Activate virtual environment
source .venv/bin/activate

echo "🎤 My_Whisper Launcher"
echo "====================="
echo ""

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
    exit 0
}

trap cleanup SIGINT SIGTERM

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
            pkill -f "python -m src.service.app_service" 2>/dev/null
            pkill -f "streamlit run" 2>/dev/null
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
            echo "Default: Run both service and UI"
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

# Start dictation service
if [ "$MODE" = "service" ] || [ "$MODE" = "all" ]; then
    echo "Starting dictation service..."
    python -m src.service.app_service $NO_OVERLAY &
    SERVICE_PID=$!
    echo "Service PID: $SERVICE_PID"
fi

# Start Streamlit UI
if [ "$MODE" = "ui" ] || [ "$MODE" = "all" ]; then
    echo "Starting Streamlit UI..."
    echo "🌐 Open http://localhost:8501 in your browser"
    streamlit run src/ui/streamlit_app.py --server.headless true --browser.gatherUsageStats false &
    UI_PID=$!
fi

echo ""
echo "Press Ctrl+C to stop"
echo ""

# Wait for processes
wait
