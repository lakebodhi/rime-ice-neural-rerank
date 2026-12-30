#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PREFIX="${RIME_NEURAL_HOME:-$HOME/.local/share/rime-ice-neural-rerank}"
PYTHON="${PYTHON:-python3}"

if [[ -x "$PREFIX/scripts/stop.sh" ]]; then
  "$PREFIX/scripts/stop.sh" || true
elif [[ -x "$ROOT/scripts/stop.sh" ]]; then
  "$ROOT/scripts/stop.sh" || true
fi

mapfile -t RIME_DIRS < <("$PYTHON" - <<PY
import sys
sys.path.insert(0, "$ROOT/scripts")
from rime_dirs import detect_rime_dirs
for path in detect_rime_dirs():
    print(path)
PY
)

for rime_dir in "${RIME_DIRS[@]:-}"; do
  [[ -z "${rime_dir}" ]] && continue
  echo "还原 Rime 目录: $rime_dir"
  rm -f "$rime_dir/lua/neural_rerank.lua"
  if [[ -f "$rime_dir/rime_ice.custom.yaml" ]]; then
    "$PYTHON" "$ROOT/scripts/patch_custom.py" remove "$rime_dir/rime_ice.custom.yaml"
  fi
done

rm -rf "$PREFIX"
echo "已卸载。请重新部署 Rime。"
