# -*- coding: utf-8 -*-
"""把 docs/报告正文v1.md 转成 Word（A4、五号宋体、1.18 倍行距、三级标题）。

约定：
- md 里 `[facts:key]` 是审计标记，输出 docx 时剔除（保留在 md 中）
- md 里表格的题注写在该表格**之后**（`*表 N ...*`），转换时移到表格上方
- `![...](path)` 插图；`*图 N ...*` 图题紧随图片
- `>` 开头的引用块与 HTML 注释不输出
用法：python src/tools_md2docx.py [输出路径]
"""
import io
import os
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "docs", "报告正文v1.md")
DEFAULT_OUT = os.path.join(ROOT, "docs", "学号-姓名.docx")

HEI, SONG = "黑体", "宋体"
MAX_H = 5.8  # 图片最大高度 cm
CAP_RE = re.compile(r"^\*([图表]\s*\d+.*)\*$")
TABLE_RE = re.compile(r"^\|(.+)\|\s*$")
SEP_RE = re.compile(r"^\|[\s:|-]+\|\s*$")
FACTS_RE = re.compile(r"\s*\[facts:[a-z0-9_]+\]")


def clean(t):
    t = FACTS_RE.sub("", t)
    t = t.replace("**", "").replace("`", "")
    return t.strip()


def set_font(run, size, bold=False, name=SONG, color=None):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = name
    run._element.get_or_add_rPr()
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    if color:
        run.font.color.rgb = color


def para(doc, text, size=10.0, bold=False, align=None, indent=True, name=SONG,
         after=1, before=0, line=1.08, color=None, keep_next=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_after, pf.space_before = Pt(after), Pt(before)
    pf.line_spacing = line
    pf.keep_with_next = keep_next
    if indent:
        pf.first_line_indent = Pt(size * 2)
    if align is not None:
        p.alignment = align
    set_font(p.add_run(text), size, bold, name, color)
    return p


def add_image(doc, path):
    full = os.path.normpath(os.path.join(ROOT, "docs", path))
    if not os.path.exists(full):
        print("  缺图:", full)
        return False
    from PIL import Image
    w, h = Image.open(full).size
    width = 11.0 if h / w <= 0.6 else min(11.0, MAX_H * w / h)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(full, width=Cm(width))
    return True


def add_table(doc, rows, caption=None):
    if caption:
        para(doc, caption, size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False,
             before=5, after=2, line=1.0, keep_next=True)
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        # 行不跨页断开
        tr = t.rows[i]._tr
        trPr = tr.get_or_add_trPr()
        el = trPr.makeelement(qn("w:cantSplit"), {})
        trPr.append(el)
        for j, cell in enumerate(row):
            c = t.cell(i, j)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            set_font(p.add_run(cell), 9, bold=(i == 0))
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


def parse(lines):
    """先解析成块，便于把表格题注挂回表格。"""
    blocks = []
    i, in_comment = 0, False
    while i < len(lines):
        s = lines[i].strip()
        if in_comment:
            in_comment = "-->" not in s
            i += 1
            continue
        if s.startswith("<!--"):
            in_comment = "-->" not in s
            i += 1
            continue
        if not s or s == "---" or s.startswith(">"):
            i += 1
            continue
        if s.startswith("# "):
            blocks.append(("title", clean(s[2:])))
        elif s.startswith("## "):
            blocks.append(("h1", clean(s[3:])))
        elif s.startswith("### "):
            blocks.append(("h2", clean(s[4:])))
        elif re.match(r"^!\[.*?\]\((.+?)\)\s*$", s):
            blocks.append(("img", re.match(r"^!\[.*?\]\((.+?)\)\s*$", s).group(1)))
        elif CAP_RE.match(s):
            cap = clean(CAP_RE.match(s).group(1))
            if cap.startswith("表") and blocks and blocks[-1][0] == "table":
                blocks[-1] = ("table", blocks[-1][1], cap)   # 题注挂到前一个表格
            else:
                blocks.append(("cap", cap))
        elif TABLE_RE.match(s):
            rows = []
            while i < len(lines) and TABLE_RE.match(lines[i].strip()):
                row = lines[i].strip()
                if not SEP_RE.match(row):
                    rows.append([clean(c) for c in row.strip("|").split("|")])
                i += 1
            blocks.append(("table", rows, None))
            continue
        elif re.match(r"^([-*]|\d+\.)\s+", s):
            blocks.append(("list", clean(re.sub(r"^([-*]|\d+\.)\s+", "", s))))
        else:
            blocks.append(("para", clean(s.strip("*"))))
        i += 1
    return blocks


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT
    blocks = parse(io.open(SRC, encoding="utf-8").read().splitlines())

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(2.0)
    sec.left_margin = sec.right_margin = Cm(2.4)
    st = doc.styles["Normal"]
    st.font.name = SONG
    st.font.size = Pt(10.5)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), SONG)

    n_img = n_tab = 0
    for b in blocks:
        kind = b[0]
        if kind == "title":
            para(doc, b[1], size=15.5, bold=True, name=HEI,
                 align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, before=0, after=6, line=1.1)
        elif kind == "h1":
            para(doc, b[1], size=12, bold=True, name=HEI, indent=False, before=6, after=2,
                 keep_next=True)
        elif kind == "h2":
            para(doc, b[1], size=10.5, bold=True, name=HEI, indent=False, before=5, after=2,
                 keep_next=True)
        elif kind == "img":
            n_img += add_image(doc, b[1])
        elif kind == "cap":
            para(doc, b[1], size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False,
                 before=1, after=5, line=1.0, color=RGBColor(0x33, 0x33, 0x33))
        elif kind == "table":
            add_table(doc, b[1], b[2])
            n_tab += 1
        elif kind == "list":
            p = para(doc, "· " + b[1], indent=False, after=1)
            p.paragraph_format.left_indent = Pt(21)
            p.paragraph_format.first_line_indent = Pt(-10.5)
        else:
            para(doc, b[1])

    doc.save(out)
    print("已生成:", out)
    print("图 %d 张、表 %d 个" % (n_img, n_tab))


if __name__ == "__main__":
    main()
