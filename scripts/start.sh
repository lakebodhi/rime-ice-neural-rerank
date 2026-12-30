#!/usr/bin/env bash
set -euo pipefail

PREFIX="${RIME_NEURAL_HOME:-$HOME/.local/share/rime-ice-neural-rerank}"
PID_FILE="$PREFIX/server.pid"
LOG_FILE="$PREFIX/server.log"
PYTHON="${PYTHON:-python3}"

if [[ -f "$PID_FILE" ]] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
  echo "服务已在运行: pid $(cat "$PID_FILE")"
  exit 0
fi

if curl -s --max-time 0.3 http://127.0.0.1:18765/health >/dev/null 2>&1; then
  echo "18765 端口已有可用服务"
  exit 0
fi

mkdir -p "$PREFIX"
cd "$PREFIX/python"
nohup "$PYTHON" "$PREFIX/python/server.py" >"$LOG_FILE" 2>&1 &
echo $! >"$PID_FILE"
sleep 0.4
if curl -s --max-time 1 http://127.0.0.1:18765/health | grep -q '"ok":true'; then
  echo "服务已启动: http://127.0.0.1:18765"
else
  echo "服务启动失败，日志: $LOG_FILE" >&2
  exit 1
fi
