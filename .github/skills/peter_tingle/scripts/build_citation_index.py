#!/usr/bin/env python3
"""
peter_tingle — 被引用文献索引生成

从 用户请点这里/被引用文献/_registry.json 读取登记条目，
按作者归集，生成 索引.md 与 按作者/{作者}.md。

用法:
  python agent/scripts/build_citation_index.py build
  python agent/scripts/build_citation_index.py validate
  python agent/scripts/build_citation_index.py list-authors
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CIT_DIR = ROOT / "用户请点这里" / "被引用文献"
REGISTRY = CIT_DIR / "_registry.json"
INDEX_MD = CIT_DIR / "索引.md"
BY_AUTHOR_DIR = CIT_DIR / "按作者"

USAGE_LABELS = {
    "paraphrase": "转述",
    "direct_quote": "直引",
    "statute": "法规条文",
}


def load_registry() -> dict[str, Any]:
    if not REGISTRY.exists():
        return {"version": 1, "citations": []}
    with REGISTRY.open(encoding="utf-8") as f:
        return json.load(f)


def save_registry(data: dict[str, Any]) -> None:
    CIT_DIR.mkdir(parents=True, exist_ok=True)
    with REGISTRY.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def normalize_author_key(entry: dict[str, Any]) -> str:
    key = entry.get("author_key") or ""
    if key:
        return str(key).strip()
    authors = entry.get("authors") or []
    if authors:
        return str(authors[0]).strip()
    return "未知作者"


def scan_draft_footnotes() -> dict[str, list[str]]:
    """Find [^id] definitions in draft files for validation."""
    found: dict[str, list[str]] = defaultdict(list)
    draft_dir = ROOT / "用户请点这里"
    for name in ("中文草稿.md", "英文草稿.md"):
        path = draft_dir / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for m in re.finditer(r"^\[\^([^\]]+)\]:\s*", text, re.MULTILINE):
            found[m.group(1)].append(name)
    return found


def render_entry_block(entry: dict[str, Any], index: int) -> str:
    usage = USAGE_LABELS.get(entry.get("usage_type", ""), entry.get("usage_type", "引用"))
    authors = "、".join(entry.get("authors") or [entry.get("author_key", "未知")])
    lines = [
        f"### 条目 {index} · `{entry.get('id', '?')}` · {usage}",
        "",
        f"- **作者**：{authors}",
        f"- **出处文件**：`{entry.get('source_file', '（未填）')}`",
        f"- **原文位置**：{entry.get('location', '（未填）')}",
        f"- **稿内文件**：`{entry.get('draft_file', '—')}`",
        f"- **稿内章节**：{entry.get('draft_section', '—')}",
        f"- **脚注**：`[^{entry.get('footnote_id', entry.get('id', ''))}]`",
        "",
        "#### 原文摘录",
        "",
        f"> {entry.get('original_text', '（未登记原文）').strip().replace(chr(10), chr(10) + '> ')}",
        "",
    ]
    excerpt = entry.get("draft_excerpt")
    if excerpt:
        lines.extend(
            [
                "#### 稿内表述",
                "",
                f"> {excerpt.strip().replace(chr(10), chr(10) + '> ')}",
                "",
            ]
        )
    return "\n".join(lines)


def cmd_build(_: argparse.Namespace) -> None:
    data = load_registry()
    citations: list[dict[str, Any]] = data.get("citations") or []
    BY_AUTHOR_DIR.mkdir(parents=True, exist_ok=True)

    by_author: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for c in citations:
        by_author[normalize_author_key(c)].append(c)

    # 索引.md
    index_lines = [
        "# 被引用文献总索引",
        "",
        f"> 共 **{len(citations)}** 条引用，**{len(by_author)}** 位作者（按 `author_key` 归集）。",
        f"> 由 `build_citation_index.py` 于本机生成；登记簿：`_registry.json`。",
        "",
        "## 按作者查阅",
        "",
        "| 作者 | 条目数 | 文件 |",
        "|------|--------|------|",
    ]
    for author in sorted(by_author.keys(), key=lambda x: x.lower()):
        safe = author.replace("/", "-").replace("\\", "-")
        fname = f"{safe}.md"
        index_lines.append(f"| {author} | {len(by_author[author])} | [按作者/{fname}](按作者/{fname}) |")

    index_lines.extend(["", "## 全部条目（按作者分组）", ""])

    for author in sorted(by_author.keys(), key=lambda x: x.lower()):
        entries = by_author[author]
        index_lines.append(f"### {author}")
        index_lines.append("")
        for i, e in enumerate(entries, 1):
            loc = e.get("location", "")
            src = e.get("source_file", "")
            draft = e.get("draft_file", "")
            index_lines.append(
                f"{i}. **{e.get('id', '?')}** — `{src}` · {loc} · 见于 `{draft}` / {e.get('draft_section', '—')}"
            )
        index_lines.append("")

    INDEX_MD.write_text("\n".join(index_lines), encoding="utf-8")

    # 按作者/*.md
    for author, entries in by_author.items():
        safe = author.replace("/", "-").replace("\\", "-")
        path = BY_AUTHOR_DIR / f"{safe}.md"
        body = [
            f"# {author}",
            "",
            f"> 本文档汇集稿内引用的、作者为 **{author}** 的全部文献摘录（共 {len(entries)} 条）。",
            "",
        ]
        for i, e in enumerate(entries, 1):
            body.append(render_entry_block(e, i))
        path.write_text("\n".join(body), encoding="utf-8")

    # 清理已不存在的作者文件
    valid = {f"{k.replace('/', '-').replace('\\', '-')}.md" for k in by_author}
    for old in BY_AUTHOR_DIR.glob("*.md"):
        if old.name not in valid:
            old.unlink()

    print(json.dumps({"built": True, "citations": len(citations), "authors": len(by_author), "index": str(INDEX_MD)}, ensure_ascii=False))


def cmd_list_authors(_: argparse.Namespace) -> None:
    data = load_registry()
    by_author: dict[str, int] = defaultdict(int)
    for c in data.get("citations") or []:
        by_author[normalize_author_key(c)] += 1
    for author in sorted(by_author.keys(), key=lambda x: x.lower()):
        print(f"  {author}: {by_author[author]} 条")


def cmd_validate(_: argparse.Namespace) -> None:
    data = load_registry()
    citations = data.get("citations") or []
    footnotes = scan_draft_footnotes()
    registry_ids = {c.get("id") for c in citations if c.get("id")}

    issues: list[str] = []
    required = ("id", "source_file", "location", "original_text", "draft_file")
    for i, c in enumerate(citations):
        for field in required:
            if not c.get(field):
                issues.append(f"条目 {i} ({c.get('id', '?')}): 缺少 `{field}`")

    for fid, files in footnotes.items():
        if fid not in registry_ids:
            issues.append(f"稿内脚注 [^{fid}]（{', '.join(files)}）未登记到 _registry.json")

    for cid in registry_ids:
        if cid and cid not in footnotes:
            issues.append(f"登记簿 id `{cid}` 在稿内未找到对应 [^{cid}]: 定义（可能尚未写入草稿）")

    if issues:
        print("校验未通过：")
        for x in issues:
            print(f"  - {x}")
        raise SystemExit(1)
    print(json.dumps({"valid": True, "citations": len(citations), "footnotes_in_drafts": len(footnotes)}, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(description="peter_tingle citation index builder")
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="生成 索引.md 与 按作者/*.md")
    p_build.set_defaults(func=cmd_build)

    p_val = sub.add_parser("validate", help="校验登记簿与稿内脚注")
    p_val.set_defaults(func=cmd_validate)

    p_list = sub.add_parser("list-authors", help="列出已登记作者")
    p_list.set_defaults(func=cmd_list_authors)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
