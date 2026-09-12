# -*- coding: utf-8 -*-
"""B12-phụ — Xuất reports/thesis.md ra Word (.docx) và HTML (self-contained).

Cách dùng:
    python scripts/export_thesis.py
Đầu ra:
    reports/thesis.docx  — Word: Times New Roman 13, giãn dòng 1.5, bảng có viền,
                           hình 01-05 chèn tự động ở mục 3.1
    reports/thesis.html  — HTML tự chứa hình (mở bằng trình duyệt, in ra PDF)
"""
import base64
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MD_PATH = ROOT / "reports" / "thesis.md"
FIG_DIR = ROOT / "reports" / "figures"

FIGURES = [
    ("01_event_distribution.png", "Hình 01. Phân bố loại hành vi trong events.csv"),
    ("02_events_per_day.png", "Hình 02. Số sự kiện theo ngày — tính thời vụ của lưu lượng"),
    ("03_top20_items.png", "Hình 03. Top 20 item có nhiều tương tác nhất"),
    ("04_visitor_longtail.png", "Hình 04. Phân bố số sự kiện theo visitor (long-tail)"),
    ("05_session_length.png", "Hình 05. Phân bố độ dài session"),
]

INSERT_BEFORE_HEADING = "3.2."

INLINE_RE = re.compile(r"(\*\*.+?\*\*|\*[^*\n]+?\*|`[^`]+?`)")


# ---------------------------------------------------------------- block parsing

def parse_blocks(text):
    lines = text.splitlines()
    blocks = []
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if s.startswith("```"):
            code = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            blocks.append(("code", "\n".join(code)))
            continue
        if s.startswith("|"):
            tbl = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tbl.append(lines[i].strip())
                i += 1
            blocks.append(("table", tbl))
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", s)
        if m:
            blocks.append(("h", (len(m.group(1)), m.group(2).strip())))
            i += 1
            continue
        if re.match(r"^-{3,}$", s):
            blocks.append(("hr", None))
            i += 1
            continue
        if s.startswith("> "):
            blocks.append(("quote", s[2:].strip()))
            i += 1
            continue
        m = re.match(r"^[-*]\s+(.*)$", s)
        if m:
            items = []
            while i < len(lines):
                m2 = re.match(r"^[-*]\s+(.*)$", lines[i].strip())
                if not m2:
                    break
                items.append(m2.group(1).strip())
                i += 1
            blocks.append(("ul", items))
            continue
        m = re.match(r"^\d+\.\s+(.*)$", s)
        if m:
            items = []
            while i < len(lines):
                m2 = re.match(r"^\d+\.\s+(.*)$", lines[i].strip())
                if not m2:
                    break
                items.append(m2.group(1).strip())
                i += 1
            blocks.append(("ol", items))
            continue
        para = [s]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(
            r"^(#{1,6}\s|\||```|> |- |\d+\. |^-{3,}$)", lines[i].strip()
        ):
            para.append(lines[i].strip())
            i += 1
        blocks.append(("p", " ".join(para)))
    return blocks


def split_inline(text):
    """Tách chuỗi inline markdown thành list[(kind, text)]; kind: t/b/i/c."""
    parts = []
    pos = 0
    for m in INLINE_RE.finditer(text):
        if m.start() > pos:
            parts.append(("t", text[pos:m.start()]))
        tok = m.group(0)
        if tok.startswith("**") and len(tok) >= 4:
            parts.append(("b", tok[2:-2]))
        elif tok.startswith("`"):
            parts.append(("c", tok[1:-1]))
        else:
            parts.append(("i", tok[1:-1]))
        pos = m.end()
    if pos < len(text):
        parts.append(("t", text[pos:]))
    return parts


def inline_to_html(text):
    out = []
    for kind, s in split_inline(text):
        s = html.escape(s)
        if kind == "b":
            out.append("<strong>%s</strong>" % s)
        elif kind == "i":
            out.append("<em>%s</em>" % s)
        elif kind == "c":
            out.append("<code>%s</code>" % s)
        else:
            out.append(s)
    return "".join(out)


def table_rows(lines):
    rows = []
    for ln in lines:
        rows.append([c.strip() for c in ln.strip().strip("|").split("|")])
    if len(rows) >= 2 and all(re.fullmatch(r":?-{2,}:?", c) for c in rows[1]):
        rows.pop(1)  # bỏ dòng separator
    return rows


# ------------------------------------------------------------------- HTML xuất

HTML_CSS = """
@page { size: A4; margin: 2cm; }
body { font-family: 'Times New Roman', 'Liberation Serif', serif; font-size: 13pt;
       line-height: 1.5; max-width: 820px; margin: 0 auto; padding: 2em 1em; color: #000; }
h1.doc-title { text-align: center; text-transform: uppercase; font-size: 16pt; }
h1 { font-size: 15pt; } h2 { font-size: 14pt; } h3 { font-size: 13pt; font-style: italic; }
h1, h2, h3 { page-break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 0.6em 0; page-break-inside: avoid; }
th, td { border: 1px solid #444; padding: 4px 8px; font-size: 11.5pt; }
th { background: #f0f0f0; text-align: center; }
pre { background: #f5f5f5; border: 1px solid #ddd; padding: 8px;
      font-family: Consolas, monospace; font-size: 10pt; white-space: pre-wrap; }
blockquote { font-style: italic; margin-left: 1.5em; border-left: 3px solid #999;
             padding-left: 1em; }
figure { text-align: center; margin: 1.2em 0; page-break-inside: avoid; }
figure img { max-width: 85%; border: 1px solid #ccc; }
figcaption { font-weight: bold; font-size: 11.5pt; margin-top: 4px; }
code { font-family: Consolas, monospace; font-size: 11pt; background: #f5f5f5; padding: 0 2px; }
"""


def write_html(md_text, out_path):
    body = []
    for kind, payload in parse_blocks(md_text):
        if kind == "h":
            lvl, txt = payload
            if lvl == 1 and txt.upper().startswith("LU"):
                body.append('<h1 class="doc-title">%s</h1>' % inline_to_html(txt))
            else:
                body.append("<h%d>%s</h%d>" % (min(lvl + 1, 4), inline_to_html(txt), min(lvl + 1, 4)))
        elif kind == "p":
            body.append("<p>%s</p>" % inline_to_html(payload))
        elif kind == "quote":
            body.append("<blockquote>%s</blockquote>" % inline_to_html(payload))
        elif kind == "ul":
            body.append("<ul>" + "".join("<li>%s</li>" % inline_to_html(x) for x in payload) + "</ul>")
        elif kind == "ol":
            body.append("<ol>" + "".join("<li>%s</li>" % inline_to_html(x) for x in payload) + "</ol>")
        elif kind == "code":
            body.append("<pre>%s</pre>" % html.escape(payload))
        elif kind == "table":
            rows = table_rows(payload)
            if not rows:
                continue
            head = "".join("<th>%s</th>" % inline_to_html(c) for c in rows[0])
            rest = "".join(
                "<tr>" + "".join("<td>%s</td>" % inline_to_html(c) for c in r) + "</tr>"
                for r in rows[1:]
            )
            body.append("<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>" % (head, rest))
        elif kind == "hr":
            body.append("<hr>")
    html_body = "\n".join(body)

    figs = []
    for fname, caption in FIGURES:
        fp = FIG_DIR / fname
        if fp.exists():
            b64 = base64.b64encode(fp.read_bytes()).decode("ascii")
            figs.append('<figure><img src="data:image/png;base64,%s" alt="%s"/>'
                        '<figcaption>%s</figcaption></figure>' % (b64, html.escape(caption), caption))
        else:
            figs.append('<figure><div>[thiếu file %s]</div><figcaption>%s</figcaption></figure>'
                        % (fname, caption))

    marker = "<h3>%s" % INSERT_BEFORE_HEADING
    idx = html_body.find(marker)
    if idx != -1:
        html_body = html_body[:idx] + "\n".join(figs) + "\n" + html_body[idx:]

    doc = ('<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"/>'
           '<title>Luận văn — Hệ thống gợi ý sản phẩm RetailRocket</title>'
           "<style>%s</style></head><body>%s</body></html>" % (HTML_CSS, html_body))
    out_path.write_text(doc, encoding="utf-8")


# ------------------------------------------------------------------- DOCX xuất

def write_docx(md_text, out_path):
    from docx import Document
    from docx.shared import Pt, Cm, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.2)
    sec.top_margin = sec.bottom_margin = Cm(2)

    def set_font(run, size=13, bold=False, italic=False, mono=False):
        name = "Courier New" if mono else "Times New Roman"
        run.font.name = name
        run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = RGBColor(0, 0, 0)

    def add_para(text="", align="justify", size=13, space_after=6,
                 italic_all=False, bold_all=False):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        p.paragraph_format.space_after = Pt(space_after)
        p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT,
                       "center": WD_ALIGN_PARAGRAPH.CENTER,
                       "justify": WD_ALIGN_PARAGRAPH.JUSTIFY}[align]
        if text:
            for kind, s in split_inline(text):
                r = p.add_run(s)
                set_font(r, size=size,
                         bold=(kind == "b") or bold_all,
                         italic=(kind == "i") or italic_all,
                         mono=(kind == "c"))
        return p

    def add_heading(text, level):
        sizes = {1: 16, 2: 14, 3: 13}
        p = doc.add_paragraph(style="Heading %d" % level)
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        p.paragraph_format.keep_with_next = True
        if level == 1:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for kind, s in split_inline(text):
            r = p.add_run(s)
            set_font(r, size=sizes.get(level, 13), bold=True,
                     italic=(level >= 3), mono=(kind == "c"))
        return p

    def add_list_item(text, number=None):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.left_indent = Cm(0.75)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        prefix = ("%d. " % number) if number else "- "
        r = p.add_run(prefix)
        set_font(r, size=13)
        for kind, s in split_inline(text):
            r = p.add_run(s)
            set_font(r, size=13, bold=(kind == "b"), italic=(kind == "i"),
                     mono=(kind == "c"))
        return p

    def add_table_block(lines):
        rows = table_rows(lines)
        if not rows:
            return
        ncols = max(len(r) for r in rows)
        tbl = doc.add_table(rows=len(rows), cols=ncols)
        tbl.style = "Table Grid"
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        for ri, row in enumerate(rows):
            for ci in range(ncols):
                txt = row[ci] if ci < len(row) else ""
                cell = tbl.cell(ri, ci)
                p = cell.paragraphs[0]
                p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
                p.paragraph_format.space_after = Pt(2)
                p.alignment = (WD_ALIGN_PARAGRAPH.CENTER if ri == 0
                               else WD_ALIGN_PARAGRAPH.LEFT)
                for kind, s in split_inline(txt):
                    r = p.add_run(s)
                    set_font(r, size=11, bold=(ri == 0 or kind == "b"),
                             italic=(kind == "i"), mono=(kind == "c"))
        # thêm đoạn trống để tránh bảng dính vào heading phía sau
        sp = doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(2)

    def add_picture(fname, caption):
        fp = FIG_DIR / fname
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(8)
        if fp.exists():
            p.add_run().add_picture(str(fp), width=Inches(5.2))
        else:
            r = p.add_run("[thiếu file %s]" % fname)
            set_font(r, size=11, italic=True)
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_after = Pt(8)
        r = cap.add_run(caption)
        set_font(r, size=11, bold=True)

    for kind, payload in parse_blocks(md_text):
        if kind == "h":
            lvl, txt = payload
            if lvl == 2 and txt.startswith(INSERT_BEFORE_HEADING):
                for fname, caption in FIGURES:
                    add_picture(fname, caption)
            add_heading(txt, lvl)
        elif kind == "p":
            add_para(payload, align="justify")
        elif kind == "quote":
            add_para(payload, align="justify", italic_all=True)
        elif kind == "ul":
            for item in payload:
                add_list_item(item)
        elif kind == "ol":
            for n, item in enumerate(payload, 1):
                add_list_item(item, number=n)
        elif kind == "code":
            for line in payload.splitlines():
                p = doc.add_paragraph()
                p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.left_indent = Cm(0.75)
                r = p.add_run(line if line else " ")
                set_font(r, size=9.5, mono=True)
        elif kind == "table":
            add_table_block(payload)
        # "hr" bỏ qua trong Word

    doc.save(str(out_path))


def main():
    if not MD_PATH.exists():
        print("KHÔNG TÌM THẤY:", MD_PATH)
        return 1
    md_text = MD_PATH.read_text(encoding="utf-8")
    write_docx(md_text, MD_PATH.with_suffix(".docx"))
    write_html(md_text, MD_PATH.with_suffix(".html"))
    for f in (MD_PATH.with_suffix(".docx"), MD_PATH.with_suffix(".html")):
        print("OK  %s  (%.0f KB)" % (f, f.stat().st_size / 1024))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())



