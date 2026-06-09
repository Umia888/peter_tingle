#!/bin/bash
# 打包分发 zip：解压后顶层文件夹为 peter_tingle/
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PARENT="$(dirname "$ROOT")"
BASENAME="$(basename "$ROOT")"
OUT="$PARENT/peter_tingle-skill.zip"

if [ "$BASENAME" != "peter_tingle" ]; then
  echo "ERROR: 项目文件夹须命名为 peter_tingle，当前为: $BASENAME"
  echo "请先将文件夹重命名为 peter_tingle 再打包。"
  exit 1
fi

cd "$PARENT"
rm -f "$OUT"
zip -r "$OUT" peter_tingle \
  -x "peter_tingle/.git/*" \
  -x "peter_tingle/.venv-export/*" \
  -x "peter_tingle/**/__pycache__/*" \
  -x "peter_tingle/**/.DS_Store" \
  -x "peter_tingle/**/node_modules/*" \
  -x "*.DS_Store"

echo "Created: $OUT"
echo "Unzip → open folder: peter_tingle"
