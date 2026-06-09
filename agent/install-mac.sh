#!/bin/bash
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AGENT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

for f in SKILL.md reference.md examples.md guide.html; do
  if [ ! -f "$AGENT/$f" ]; then
    echo "ERROR: agent/$f not found. Re-download the zip."
    exit 1
  fi
done
for s in export_document.py build_citation_index.py; do
  if [ ! -f "$AGENT/scripts/$s" ]; then
    echo "ERROR: agent/scripts/$s not found. Re-download the zip."
    exit 1
  fi
done

install_skill_dir() {
  local target="$1"
  mkdir -p "$target"
  cp "$AGENT/SKILL.md" "$AGENT/reference.md" "$AGENT/examples.md" "$AGENT/guide.html" "$target/"
  rm -rf "$target/formats" "$target/scripts"
  cp -R "$AGENT/formats" "$AGENT/scripts" "$target/"
}

install_skill_dir .cursor/skills/peter_tingle
install_skill_dir .github/skills/peter_tingle
install_skill_dir .claude/skills/peter_tingle

if [ -f "$AGENT/copilot-instructions.md" ]; then
  mkdir -p .github
  cp "$AGENT/copilot-instructions.md" .github/copilot-instructions.md
fi

echo "Done! Agent skill installed to:"
echo "  .cursor/skills/peter_tingle/  (Cursor)"
echo "  .github/skills/peter_tingle/  (VS Code Copilot)"
echo "  .claude/skills/peter_tingle/  (Claude Code)"
echo "Your writing files are in: $ROOT/用户请点这里/"
echo "Open this folder in Cursor, VS Code, or Claude Code: $ROOT"
