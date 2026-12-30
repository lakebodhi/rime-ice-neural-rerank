#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PREFIX="${RIME_NEURAL_HOME:-$HOME/.local/share/rime-ice-neural-rerank}"
PYTHON="${PYTHON:-python3}"

need() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "缺少命令: $1" >&2
    exit 1
  }
}

need "$PYTHON"
need curl
"$PYTHON" -c "import numpy" >/dev/null 2>&1 || {
  echo "缺少 Python 包 numpy。可先执行: $PYTHON -m pip install --user numpy" >&2
  exit 1
}

MODEL="$ROOT/models/sentence-model.safetensors"
if [[ ! -f "$MODEL" ]]; then
  echo "找不到模型文件: $MODEL" >&2
  exit 1
fi

echo "安装到 $PREFIX"
mkdir -p "$PREFIX/lua" "$PREFIX/python" "$PREFIX/models" "$PREFIX/scripts"
cp "$ROOT/lua/neural_rerank.lua" "$PREFIX/lua/neural_rerank.lua"
cp "$ROOT/python/ime_lm.py" "$PREFIX/python/ime_lm.py"
cp "$ROOT/python/server.py" "$PREFIX/python/server.py"
cp "$MODEL" "$PREFIX/models/sentence-model.safetensors"
cp "$ROOT/scripts/start.sh" "$PREFIX/scripts/start.sh"
cp "$ROOT/scripts/stop.sh" "$PREFIX/scripts/stop.sh"
chmod +x "$PREFIX/scripts/start.sh" "$PREFIX/scripts/stop.sh"

mapfile -t RIME_DIRS < <("$PYTHON" - <<PY
import sys
sys.path.insert(0, "$ROOT/scripts")
from rime_dirs import detect_rime_dirs
for path in detect_rime_dirs():
    print(path)
PY
)

if [[ ${#RIME_DIRS[@]} -eq 0 ]]; then
  echo "没有找到已安装雾凇的 Rime 用户目录。"
  echo "请设置 RIME_USER_DIR 后重试，例如:"
  echo "  RIME_USER_DIR=\$HOME/.config/ibus/rime $0"
  exit 1
fi

for rime_dir in "${RIME_DIRS[@]}"; do
  echo "配置 Rime 目录: $rime_dir"
  mkdir -p "$rime_dir/lua"
  cp "$PREFIX/lua/neural_rerank.lua" "$rime_dir/lua/neural_rerank.lua"
  "$PYTHON" "$ROOT/scripts/patch_custom.py" merge "$rime_dir/rime_ice.custom.yaml"
done

"$PREFIX/scripts/start.sh"

echo
echo "安装完成。请重新部署 Rime，例如:"
echo "  ibus restart"
echo "或在输入法菜单里点「重新部署」。"
echo
echo "验证:"
echo "  curl -s http://127.0.0.1:18765/health"
echo "然后输入 zheshiyigehaozhuyi ，首选应更容易出现「这是一个好主意」。"
