#!/bin/bash
# 安装导出依赖（Word 脚注 + 可选 PDF）
set -e
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
VENV="$ROOT/.venv-export"
cd "$ROOT"

if [ ! -d "$VENV" ]; then
  python3 -m venv "$VENV"
fi
"$VENV/bin/pip" install -q -r agent/scripts/requirements-export.txt

echo "Export venv ready: $VENV"
echo "Optional for PDF: install pandoc (https://pandoc.org) and/or LibreOffice for docx→pdf"
if command -v pandoc >/dev/null 2>&1; then
  echo "  pandoc: $(pandoc --version | head -1)"
else
  echo "  pandoc: not found (PDF via LaTeX may be unavailable)"
fi
