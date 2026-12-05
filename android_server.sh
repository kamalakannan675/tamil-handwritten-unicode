#!/usr/bin/env bash
# android_server.sh - Lightweight Flask server lifecycle manager for Android (6 GB RAM)
# Usage: bash android_server.sh {start|stop|restart|status|logs}

set -euo pipefail

PROJECT_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
RUNTIME_DIR="$PROJECT_ROOT/temp"
PID_FILE="$RUNTIME_DIR/android_server.pid"
LOG_FILE="$RUNTIME_DIR/android_server.log"

HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8000}"

export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
export MKL_NUM_THREADS="${MKL_NUM_THREADS:-1}"
export TORCH_NUM_THREADS="${TORCH_NUM_THREADS:-1}"
export PYTHONUNBUFFERED="1"
export HOST
export PORT

mkdir -p "$RUNTIME_DIR"

is_running() {
    if [ -f "$PID_FILE" ]; then
        local pid
        pid="$(cat "$PID_FILE" 2>/dev/null || true)"
        if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
            return 0
        fi
    fi
    return 1
}

port_in_use() {
    python3 - "$HOST" "$PORT" <<'PY'
import socket, sys
host, port = sys.argv[1], int(sys.argv[2])
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.settimeout(0.5)
    sys.exit(0 if s.connect_ex((host, port)) == 0 else 1)
PY
}

wait_for_health() {
    local i=0
    while [ "$i" -lt 20 ]; do
        if curl -fsS "http://$HOST:$PORT/health" >/dev/null 2>&1; then
            return 0
        fi
        if ! is_running; then
            return 1
        fi
        sleep 0.5
        i=$((i + 1))
    done
    return 1
}

start_server() {
    if is_running; then
        echo "Server already running (PID $(cat "$PID_FILE")) at http://$HOST:$PORT"
        return 0
    fi

    if port_in_use; then
        echo "ERROR: Port $PORT on $HOST is already in use. Set PORT=<alt_port> and retry."
        return 1
    fi

    echo "Starting Tamil OCR Flask server on http://$HOST:$PORT (TORCH_NUM_THREADS=$TORCH_NUM_THREADS)..."
    nohup python3 "$PROJECT_ROOT/app/main.py" >"$LOG_FILE" 2>&1 </dev/null &
    local pid=$!
    echo "$pid" >"$PID_FILE"

    if wait_for_health; then
        echo "Server started cleanly (PID $pid). Open http://$HOST:$PORT in your mobile browser."
    else
        echo "ERROR: Server failed health check. Recent logs:"
        tail -n 30 "$LOG_FILE" || true
        rm -f "$PID_FILE"
        return 1
    fi
}

stop_server() {
    if ! is_running; then
        rm -f "$PID_FILE"
        echo "Server is not running."
        return 0
    fi

    local pid
    pid="$(cat "$PID_FILE")"
    echo "Stopping server (PID $pid)..."
    kill "$pid" 2>/dev/null || true

    local i=0
    while [ "$i" -lt 15 ]; do
        if ! kill -0 "$pid" 2>/dev/null; then
            rm -f "$PID_FILE"
            echo "Server stopped."
            return 0
        fi
        sleep 0.3
        i=$((i + 1))
    done

    kill -9 "$pid" 2>/dev/null || true
    rm -f "$PID_FILE"
    echo "Server stopped (forced)."
}

status_server() {
    if is_running; then
        local pid
        pid="$(cat "$PID_FILE")"
        echo "RUNNING (PID $pid) -> http://$HOST:$PORT"
        curl -fsS "http://$HOST:$PORT/health" && echo "" || echo "Warning: /health check did not respond."
    else
        echo "STOPPED"
        return 1
    fi
}

show_logs() {
    if [ -f "$LOG_FILE" ]; then
        tail -n 50 "$LOG_FILE"
    else
        echo "No log file at $LOG_FILE"
    fi
}

case "${1:-status}" in
    start)   start_server ;;
    stop)    stop_server ;;
    restart) stop_server; start_server ;;
    status)  status_server ;;
    logs)    show_logs ;;
    *)
        echo "Usage: bash android_server.sh {start|stop|restart|status|logs}"
        exit 2
        ;;
esac
