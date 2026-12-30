#!/usr/bin/env bash
set -euo pipefail

PREFIX="${RIME_NEURAL_HOME:-$HOME/.local/share/rime-ice-neural-rerank}"
PID_FILE="$PREFIX/server.pid"

if [[ -f "$PID_FILE" ]]; then
  pid="$(cat "$PID_FILE")"
  if kill -0 "$pid" 2>/dev/null; then
    kill "$pid" || true
    sleep 0.2
  fi
  rm -f "$PID_FILE"
fi

echo "服务已停止"
