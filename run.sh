#!/bin/bash
# MOUTH Launch Script
# Single entry point — delegates to MOUTH.app or runs inline

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT=8662
PID_FILE="$HOME/.mywhisper/mywhisper.pid"
MOUTH_APP="$HOME/Applications/MOUTH.app"
MODE="all"
NO_OVERLAY=""
USE_APP=1

while [[ $# -gt 0 ]]; do
    case "$1" in
        --service|-s)
            MODE="service"
            USE_APP=0
            shift
            ;;
        --ui)
            MODE="ui"
            USE_APP=0
            shift
            ;;
        --no-overlay)
            NO_OVERLAY="--no-overlay"
            USE_APP=0
            shift
            ;;
        --stop)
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
            ;;
        --help)
            echo "Usage: ./run.sh [options]"
            echo ""
            echo "Options:"
            echo "  --service, -s   Run dictation service only"
            echo "  --ui            Run Streamlit web UI only"
            echo "  --no-overlay    Disable overlay window for direct service launch"
            echo "  --stop          Stop all running services"
            echo "  --help          Show this help"
            echo ""
            echo "Default: Launch MOUTH.app when installed, otherwise run service + Streamlit"
            echo ""
            echo "Controls:"
            echo "  Hold Ctrl+Option    Start dictation (release to transcribe)"
            echo "  Cmd+1..5            Quick-paste favorite transcripts"
            echo "  Web UI              http://localhost:$PORT"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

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
if [ "$USE_APP" = "1" ] && [ -d "$MOUTH_APP" ]; then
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
    if [ ! -x "$VENV" ]; then
        echo "Python virtual environment not found at $VENV"
        echo "Create it with: python3 -m venv .venv && .venv/bin/python -m pip install -e '.[dev]'"
        exit 1
    fi
    mkdir -p "$(dirname "$PID_FILE")"
    echo $$ > "$PID_FILE"

    cleanup() {
        kill ${SERVICE_PID:-} ${UI_PID:-} 2>/dev/null
        rm -f "$PID_FILE"
        exit 0
    }
    trap cleanup SIGINT SIGTERM EXIT

    if [ "$MODE" = "service" ] || [ "$MODE" = "all" ]; then
        SERVICE_ARGS="$NO_OVERLAY"
        if [ "$MODE" = "all" ] && [ -z "$SERVICE_ARGS" ]; then
            SERVICE_ARGS="--no-overlay"
        fi
        "$VENV" -m src.service.app_service $SERVICE_ARGS &
        SERVICE_PID=$!
        echo "Service PID: $SERVICE_PID"
    fi

    if [ "$MODE" = "ui" ] || [ "$MODE" = "all" ]; then
        "$VENV" -m streamlit run src/ui/streamlit_app.py \
            --server.port $PORT --server.headless true \
            --browser.gatherUsageStats false &
        UI_PID=$!
        echo "Web UI: http://localhost:$PORT"
    fi

    echo ""
    echo "Press Ctrl+C to stop"
    wait
fi
