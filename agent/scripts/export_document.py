#!/usr/bin/env python3
"""
peter_tingle — 多语言 Markdown → Word（原生脚注）/ PDF 导出

脚注写法（与 Pandoc 兼容）：
  正文引用[^1]，另一处[^smith2020]。

  [^1]: 第一条脚注内容。
  [^smith2020]: Author, *Title* (Publisher, 2020).

用法:
  python agent/scripts/export_document.py list-formats
  python agent/scripts/export_document.py export --input 用户请点这里/英文草稿.md --format aglc4-en --output 用户请点这里/导出/essay.docx
  python agent/scripts/export_document.py export --input ... --format aglc4-en --pdf
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]
AGENT = ROOT / "agent"
PRESET_FORMATS = AGENT / "formats"
USER_FORMATS = ROOT / "用户请点这里" / "导出格式"
DEFAULT_OUTPUT_DIR = ROOT / "用户请点这里" / "导出"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NSMAP = {"w": W_NS}


# ---------------------------------------------------------------------------
# Format loading
# ---------------------------------------------------------------------------


def load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def preset_dirs() -> list[Path]:
    index = PRESET_FORMATS / "formats-index.json"
    if not index.exists():
        return [p for p in PRESET_FORMATS.iterdir() if p.is_dir()]
    data = load_json(index)
    return [PRESET_FORMATS / p["path"] for p in data.get("presets", [])]


def list_all_formats() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for d in preset_dirs():
        fp = d / "format.json"
        if fp.exists():
            spec = load_json(fp)
            spec["source"] = "preset"
            spec["dir"] = str(d)
            items.append(spec)
    if USER_FORMATS.exists():
        for d in sorted(USER_FORMATS.iterdir()):
            if not d.is_dir() or d.name.startswith("."):
                continue
            fp = d / "format.json"
            if fp.exists():
                spec = load_json(fp)
                spec["source"] = "user"
                spec["dir"] = str(d)
                items.append(spec)
    return items


def resolve_format(fmt_id: str) -> tuple[dict[str, Any], Path]:
    if fmt_id in ("none", "plain"):
        fmt_id = "plain"
    for item in list_all_formats():
        if item.get("id") == fmt_id:
            return item, Path(item["dir"])
    user_path = USER_FORMATS / fmt_id
    if (user_path / "format.json").exists():
        spec = load_json(user_path / "format.json")
        spec["dir"] = str(user_path)
        return spec, user_path
    raise SystemExit(f"未知格式: {fmt_id}。运行 list-formats 查看可用格式。")


# ---------------------------------------------------------------------------
# Markdown parsing
# ---------------------------------------------------------------------------

FOOTNOTE_DEF_RE = re.compile(r"^\[\^([^\]]+)\]:\s*(.*)$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")


@dataclass
class InlinePart:
    text: str
    bold: bool = False
    footnote_id: str | None = None


@dataclass
class Block:
    kind: str  # heading, paragraph, blank
    level: int = 0
    parts: list[InlinePart] = field(default_factory=list)


def parse_inline(text: str) -> list[InlinePart]:
    parts: list[InlinePart] = []
    pattern = re.compile(r"\[\^([^\]]+)\]|\*\*(.+?)\*\*")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            plain = text[pos : m.start()]
            if plain:
                parts.append(InlinePart(plain))
        if m.group(1):
            parts.append(InlinePart("", footnote_id=m.group(1)))
        elif m.group(2):
            parts.append(InlinePart(m.group(2), bold=True))
        pos = m.end()
    if pos < len(text):
        parts.append(InlinePart(text[pos:]))
    return parts if parts else [InlinePart(text)]


def parse_markdown(content: str) -> tuple[list[Block], dict[str, str]]:
    footnotes: dict[str, str] = {}
    blocks: list[Block] = []
    for raw_line in content.splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            blocks.append(Block(kind="blank"))
            continue
        fm = FOOTNOTE_DEF_RE.match(line)
        if fm:
            fid, body = fm.group(1), fm.group(2)
            footnotes[fid] = body
            continue
        hm = HEADING_RE.match(line)
        if hm:
            level = len(hm.group(1))
            blocks.append(Block(kind="heading", level=level, parts=parse_inline(hm.group(2))))
            continue
        if line.strip() in ("---", "***", "___"):
            continue
        if line.startswith(">"):
            line = line.lstrip(">").strip()
        blocks.append(Block(kind="paragraph", parts=parse_inline(line)))
    return blocks, footnotes


def extract_body_from_md_file(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    # Use content after first "## 正文" / "## Body" / "## 正文区" if present
    markers = ("## 正文区", "## 正文", "## Body", "### Body", "### 正文")
    for m in markers:
        idx = text.find(m)
        if idx != -1:
            return text[idx:]
    # Skip YAML-like front matter in md
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4 :]
    return text


# ---------------------------------------------------------------------------
# Word OOXML footnotes
# ---------------------------------------------------------------------------


def qn(tag: str) -> str:
    prefix, local = tag.split(":")
    return f"{{{NSMAP[prefix]}}}{local}"


def ensure_footnotes_part(document) -> Any:
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.opc.part import Part
    from docx.opc.packuri import PackURI
    from docx.oxml import OxmlElement

    part = document.part
    for rel in part.rels.values():
        if "footnotes" in rel.reltype:
            return rel.target_part

    footnotes = OxmlElement("w:footnotes")
    for fid, ftype in (("-1", "separator"), ("0", "continuationSeparator")):
        fn = OxmlElement("w:footnote")
        fn.set(qn("w:type"), ftype)
        fn.set(qn("w:id"), fid)
        p = OxmlElement("w:p")
        r = OxmlElement("w:r")
        tag = "w:separator" if ftype == "separator" else "w:continuationSeparator"
        r.append(OxmlElement(tag))
        p.append(r)
        fn.append(p)
        footnotes.append(fn)

    footnotes_part = Part(
        PackURI("/word/footnotes.xml"),
        "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml",
        ET.tostring(footnotes, encoding="utf-8", xml_declaration=True),
        part.package,
    )
    part.relate_to(footnotes_part, RT.FOOTNOTES)
    return footnotes_part


def add_footnote_to_part(footnotes_part, note_id: int, text: str, fmt: dict) -> None:
    from docx.oxml import OxmlElement

    root = ET.fromstring(footnotes_part.blob)
    fn = ET.SubElement(root, qn("w:footnote"))
    fn.set(qn("w:id"), str(note_id))
    p = ET.SubElement(fn, qn("w:p"))
    r = ET.SubElement(p, qn("w:r"))
    rpr = ET.SubElement(r, qn("w:rPr"))
    sz = ET.SubElement(rpr, qn("w:sz"))
    sz.set(qn("w:val"), str(int(fmt.get("fonts", {}).get("footnote", {}).get("size_pt", 10) * 2)))
    t = ET.SubElement(r, qn("w:t"))
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    footnotes_part._blob = ET.tostring(root, encoding="utf-8", xml_declaration=True)


def add_footnote_reference(paragraph, note_id: int) -> None:
    from docx.oxml import OxmlElement

    run = paragraph.add_run()
    ref = OxmlElement("w:footnoteReference")
    ref.set(qn("w:id"), str(note_id))
    run._r.append(ref)


# ---------------------------------------------------------------------------
# DOCX builder
# ---------------------------------------------------------------------------


def cm_to_twips(cm: float) -> int:
    return int(cm / 2.54 * 1440)


def apply_font(run, font_spec: dict, lang_fonts: dict | None = None) -> None:
    from docx.shared import Pt

    latin = font_spec.get("latin", "Times New Roman")
    east = font_spec.get("east_asia", latin)
    if lang_fonts:
        latin = lang_fonts.get("latin", latin)
        east = lang_fonts.get("east_asia", east)
    run.font.name = latin
    run.font.size = Pt(font_spec.get("size_pt", 12))
    run.bold = font_spec.get("bold", False)
    r = run._r
    rpr = r.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)
    rfonts.set(qn("w:eastAsia"), east)


def setup_page(document, page: dict) -> None:
    from docx.shared import Cm

    sec = document.sections[0]
    sec.page_width = Cm(page.get("width_cm", 21))
    sec.page_height = Cm(page.get("height_cm", 29.7))
    sec.top_margin = Cm(page.get("margin_top_cm", 2.54))
    sec.bottom_margin = Cm(page.get("margin_bottom_cm", 2.54))
    sec.left_margin = Cm(page.get("margin_left_cm", 3.17))
    sec.right_margin = Cm(page.get("margin_right_cm", 3.17))


def set_paragraph_format(paragraph, para_spec: dict, align: str | None = None) -> None:
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
    from docx.shared import Inches, Pt

    pf = paragraph.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = para_spec.get("line_spacing", 1.5)
    pf.space_after = Pt(para_spec.get("space_after_pt", 0))
    if "first_line_indent_inch" in para_spec and para_spec["first_line_indent_inch"]:
        pf.first_line_indent = Inches(para_spec["first_line_indent_inch"])
    elif "first_line_indent_cm" in para_spec:
        from docx.shared import Cm

        pf.first_line_indent = Cm(para_spec["first_line_indent_cm"])
    if align == "center":
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER


def detect_script_char(ch: str) -> str:
    o = ord(ch)
    if 0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF:
        return "zh"
    if 0x3040 <= o <= 0x30FF or 0x31F0 <= o <= 0x31FF:
        return "ja"
    if 0xAC00 <= o <= 0xD7AF or 0x1100 <= o <= 0x11FF:
        return "ko"
    return "en"


def font_for_char(ch: str, spec: dict) -> dict | None:
    langs = spec.get("languages", {})
    script = detect_script_char(ch)
    if script in langs:
        return langs[script]
    if script == "en" and any(c in ch for c in "áéíóúñü¿¡"):
        return langs.get("es", langs.get("en"))
    return langs.get("en") or langs.get("zh")


def write_rich_paragraph(document, block: Block, style_key: str, spec: dict, footnotes_map: dict[str, str], fn_part, fn_id_counter: list[int]) -> None:
    fonts = spec.get("fonts", {})
    para_spec = spec.get("paragraph", {})
    font_key = style_key if style_key in fonts else "body"
    font_spec = fonts[font_key]
    align = font_spec.get("align")
    p = document.add_paragraph()
    set_paragraph_format(p, para_spec, align)

    for part in block.parts:
        if part.footnote_id:
            fid = part.footnote_id
            note_text = footnotes_map.get(fid, f"[missing footnote: {fid}]")
            fn_id_counter[0] += 1
            nid = fn_id_counter[0]
            add_footnote_to_part(fn_part, nid, note_text, spec)
            add_footnote_reference(p, nid)
            continue
        if not part.text:
            continue
        run = p.add_run(part.text)
        lang_font = None
        for ch in part.text:
            lang_font = font_for_char(ch, spec)
            if lang_font:
                break
        apply_font(run, font_spec, lang_font)
        run.bold = part.bold or font_spec.get("bold", False)


def build_docx(blocks: list[Block], footnotes: dict[str, str], spec: dict, output: Path) -> Path:
    from docx import Document

    document = Document()
    setup_page(document, spec.get("page", {}))
    fn_part = ensure_footnotes_part(document)
    fn_id_counter = [0]

    for block in blocks:
        if block.kind == "blank":
            document.add_paragraph()
            continue
        if block.kind == "heading":
            key = f"heading{min(block.level, 3)}"
            write_rich_paragraph(document, block, key, spec, footnotes, fn_part, fn_id_counter)
            continue
        if block.kind == "paragraph":
            write_rich_paragraph(document, block, "body", spec, footnotes, fn_part, fn_id_counter)

    output.parent.mkdir(parents=True, exist_ok=True)
    document.save(str(output))
    return output


def try_pandoc_export(md_path: Path, output: Path, format_dir: Path, to: str) -> bool:
    ref = format_dir / "reference.docx"
    if not ref.exists():
        return False
    pandoc = shutil.which("pandoc")
    if not pandoc:
        return False
    cmd = [pandoc, str(md_path), "-o", str(output), f"--reference-doc={ref}"]
    if to == "pdf":
        engine = shutil.which("xelatex") and "xelatex" or shutil.which("pdflatex") and "pdflatex"
        if not engine:
            return False
        cmd.extend(["--pdf-engine", engine, "-V", "geometry:margin=2.54cm"])
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        return output.exists()
    except subprocess.CalledProcessError:
        return False


def docx_to_pdf(docx_path: Path, pdf_path: Path) -> bool:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice:
        try:
            subprocess.run(
                [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(pdf_path.parent), str(docx_path)],
                check=True,
                capture_output=True,
            )
            generated = pdf_path.parent / (docx_path.stem + ".pdf")
            if generated.exists() and generated != pdf_path:
                generated.rename(pdf_path)
            return pdf_path.exists()
        except subprocess.CalledProcessError:
            pass
    pandoc = shutil.which("pandoc")
    if pandoc and shutil.which("xelatex"):
        try:
            subprocess.run(
                [pandoc, str(docx_path), "-o", str(pdf_path), "--pdf-engine=xelatex"],
                check=True,
                capture_output=True,
            )
            return pdf_path.exists()
        except subprocess.CalledProcessError:
            pass
    return False


def export_document(
    input_path: Path,
    fmt_id: str,
    output: Path | None,
    also_pdf: bool,
    pdf_only: bool,
) -> dict[str, Any]:
    spec, format_dir = resolve_format(fmt_id)
    body = extract_body_from_md_file(input_path)
    blocks, footnotes = parse_markdown(body)

    stem = input_path.stem
    out_dir = DEFAULT_OUTPUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    docx_path = output or out_dir / f"{stem}-{spec['id']}.docx"
    if docx_path.suffix.lower() != ".docx":
        docx_path = docx_path.with_suffix(".docx")
    pdf_path = docx_path.with_suffix(".pdf")

    result: dict[str, Any] = {"format": spec["id"], "format_name": spec.get("name"), "input": str(input_path)}

    used_pandoc = False
    if (format_dir / "reference.docx").exists() and shutil.which("pandoc"):
        tmp_md = out_dir / f".{stem}-export-tmp.md"
        tmp_md.write_text(body, encoding="utf-8")
        used_pandoc = try_pandoc_export(tmp_md, docx_path, format_dir, "docx")
        tmp_md.unlink(missing_ok=True)

    if not used_pandoc:
        build_docx(blocks, footnotes, spec, docx_path)

    result["docx"] = str(docx_path)
    result["footnotes_count"] = len(footnotes)
    result["engine"] = "pandoc+reference" if used_pandoc else "python-docx"

    guide = spec.get("footnotes", {}).get("guide")
    if guide:
        gp = format_dir / guide
        if gp.exists():
            result["citation_guide"] = str(gp)

    if also_pdf or pdf_only:
        if docx_to_pdf(docx_path, pdf_path):
            result["pdf"] = str(pdf_path)
        else:
            result["pdf"] = None
            result["pdf_note"] = "PDF 未生成：请安装 LibreOffice（soffice）或 pandoc+xelatex，或用 Word 打开 docx 另存为 PDF。"

    return result


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def cmd_list_formats(_: argparse.Namespace) -> None:
    print("可用导出格式（preset + 用户自定义）：\n")
    for item in list_all_formats():
        src = "内置" if item.get("source") == "preset" else "用户"
        langs = ", ".join(item.get("languages", [])) if isinstance(item.get("languages"), list) else ""
        print(f"  [{item['id']}] {item.get('name')} ({src})")
        if langs:
            print(f"      语种: {langs}")
        cite = item.get("citation_style") or item.get("citation")
        if cite and cite != "none":
            print(f"      引用: {cite}")
        print()


def cmd_export(args: argparse.Namespace) -> None:
    input_path = Path(args.input)
    if not input_path.is_absolute():
        input_path = ROOT / input_path
    if not input_path.exists():
        raise SystemExit(f"找不到输入文件: {input_path}")

    output = Path(args.output) if args.output else None
    if output and not output.is_absolute():
        output = ROOT / output

    result = export_document(
        input_path=input_path,
        fmt_id=args.format,
        output=output,
        also_pdf=args.pdf or args.pdf_only,
        pdf_only=args.pdf_only,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="peter_tingle document export")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list-formats", help="列出内置与用户格式")
    p_list.set_defaults(func=cmd_list_formats)

    p_exp = sub.add_parser("export", help="导出 Word / PDF")
    p_exp.add_argument("--input", "-i", required=True, help="Markdown 源文件")
    p_exp.add_argument("--format", "-f", default="plain", help="格式 id（list-formats 查看）")
    p_exp.add_argument("--output", "-o", help="输出路径（默认 用户请点这里/导出/）")
    p_exp.add_argument("--pdf", action="store_true", help="同时导出 PDF")
    p_exp.add_argument("--pdf-only", action="store_true", help="仅 PDF（仍经 docx 转换）")
    p_exp.set_defaults(func=cmd_export)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
