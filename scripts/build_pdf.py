#!/usr/bin/env python3
"""Build the Chinese PDF guide with ReportLab."""

from __future__ import annotations

import html
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "guide.md"
POSTER = ROOT / "assets" / "poster.png"
OUT = ROOT / "docs" / "codex_remote_workflow.pdf"


def register_fonts() -> tuple[str, str, str]:
    candidates = [
        Path("/mnt/c/Windows/Fonts/msyh.ttc"),
        Path("/mnt/c/Windows/Fonts/simhei.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    bold_candidates = [
        Path("/mnt/c/Windows/Fonts/msyhbd.ttc"),
        Path("/mnt/c/Windows/Fonts/simhei.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    mono_candidates = [
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
        Path("/mnt/c/Windows/Fonts/consola.ttf"),
    ]

    regular = next((p for p in candidates if p.exists()), None)
    bold = next((p for p in bold_candidates if p.exists()), regular)
    mono = next((p for p in mono_candidates if p.exists()), regular)
    if not regular:
        raise RuntimeError("No usable font found")

    pdfmetrics.registerFont(TTFont("GuideCJK", str(regular)))
    pdfmetrics.registerFont(TTFont("GuideCJKBold", str(bold)))
    pdfmetrics.registerFont(TTFont("GuideMono", str(mono)))
    return "GuideCJK", "GuideCJKBold", "GuideMono"


def make_styles(font: str, bold_font: str, mono_font: str):
    styles = getSampleStyleSheet()
    base = ParagraphStyle(
        "GuideBody",
        parent=styles["BodyText"],
        fontName=font,
        fontSize=10.5,
        leading=16,
        textColor=colors.HexColor("#1f2933"),
        spaceAfter=7,
        wordWrap="CJK",
    )
    h1 = ParagraphStyle(
        "GuideH1",
        parent=base,
        fontName=bold_font,
        fontSize=22,
        leading=28,
        textColor=colors.HexColor("#0f3d3e"),
        spaceBefore=8,
        spaceAfter=14,
        wordWrap="CJK",
    )
    h2 = ParagraphStyle(
        "GuideH2",
        parent=base,
        fontName=bold_font,
        fontSize=15,
        leading=21,
        textColor=colors.HexColor("#135d66"),
        spaceBefore=14,
        spaceAfter=8,
        wordWrap="CJK",
    )
    h3 = ParagraphStyle(
        "GuideH3",
        parent=base,
        fontName=bold_font,
        fontSize=12.2,
        leading=17,
        textColor=colors.HexColor("#0f766e"),
        spaceBefore=10,
        spaceAfter=6,
        wordWrap="CJK",
    )
    title = ParagraphStyle(
        "CoverTitle",
        parent=h1,
        alignment=TA_CENTER,
        fontSize=25,
        leading=32,
        spaceAfter=10,
    )
    subtitle = ParagraphStyle(
        "CoverSubtitle",
        parent=base,
        alignment=TA_CENTER,
        fontSize=12,
        leading=18,
        textColor=colors.HexColor("#52616b"),
    )
    code = ParagraphStyle(
        "GuideCode",
        fontName=mono_font,
        fontSize=8.2,
        leading=11,
        textColor=colors.HexColor("#102a43"),
        backColor=colors.HexColor("#f4f7f9"),
        borderColor=colors.HexColor("#d9e2ec"),
        borderWidth=0.5,
        borderPadding=7,
        leftIndent=0,
        rightIndent=0,
        spaceBefore=5,
        spaceAfter=9,
    )
    bullet = ParagraphStyle(
        "GuideBullet",
        parent=base,
        leftIndent=14,
        firstLineIndent=0,
        bulletIndent=4,
        spaceAfter=4,
        wordWrap="CJK",
    )
    small = ParagraphStyle(
        "Small",
        parent=base,
        fontSize=8.6,
        leading=12,
        textColor=colors.HexColor("#52616b"),
        wordWrap="CJK",
    )
    table_cell = ParagraphStyle(
        "TableCell",
        parent=base,
        fontSize=9,
        leading=12.5,
        spaceAfter=0,
        wordWrap="CJK",
    )
    return {
        "base": base,
        "h1": h1,
        "h2": h2,
        "h3": h3,
        "title": title,
        "subtitle": subtitle,
        "code": code,
        "bullet": bullet,
        "small": small,
        "table_cell": table_cell,
    }


def inline_markup(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<font name='GuideMono'>\1</font>", escaped)
    return escaped


def table_from_rows(rows: list[str], styles: dict) -> Table:
    parsed = []
    for row in rows:
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        parsed.append([Paragraph(inline_markup(c), styles["table_cell"]) for c in cells])

    col_count = max(len(r) for r in parsed)
    widths = [16.2 * cm / col_count] * col_count
    table = Table(parsed, colWidths=widths, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6f4f1")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0f3d3e")),
                ("FONTNAME", (0, 0), (-1, 0), "GuideCJKBold"),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5df")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def flush_paragraph(lines: list[str], story: list, styles: dict) -> None:
    if not lines:
        return
    text = " ".join(line.strip() for line in lines).strip()
    if text:
        story.append(Paragraph(inline_markup(text), styles["base"]))
    lines.clear()


def parse_markdown(markdown: str, styles: dict) -> list:
    story: list = []
    paragraph: list[str] = []
    code_lines: list[str] = []
    table_lines: list[str] = []
    in_code = False
    bullets: list[ListItem] = []

    def flush_bullets() -> None:
        nonlocal bullets
        if bullets:
            story.append(
                ListFlowable(
                    bullets,
                    bulletType="bullet",
                    start="circle",
                    leftIndent=14,
                    bulletFontName="GuideCJK",
                    bulletFontSize=8,
                )
            )
            bullets = []

    def flush_table() -> None:
        nonlocal table_lines
        if table_lines:
            useful = [r for r in table_lines if not re.match(r"^\|\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?$", r)]
            if useful:
                story.append(table_from_rows(useful, styles))
                story.append(Spacer(1, 8))
            table_lines = []

    for raw in markdown.splitlines():
        line = raw.rstrip()
        if line.startswith("```"):
            flush_paragraph(paragraph, story, styles)
            flush_bullets()
            flush_table()
            if in_code:
                story.append(Preformatted("\n".join(code_lines), styles["code"], maxLineLength=88))
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue

        if in_code:
            code_lines.append(line)
            continue

        if line.startswith("|"):
            flush_paragraph(paragraph, story, styles)
            flush_bullets()
            table_lines.append(line)
            continue
        else:
            flush_table()

        if not line.strip():
            flush_paragraph(paragraph, story, styles)
            flush_bullets()
            continue

        if line.startswith("# "):
            flush_paragraph(paragraph, story, styles)
            flush_bullets()
            story.append(Paragraph(inline_markup(line[2:].strip()), styles["h1"]))
        elif line.startswith("## "):
            flush_paragraph(paragraph, story, styles)
            flush_bullets()
            story.append(Paragraph(inline_markup(line[3:].strip()), styles["h2"]))
        elif line.startswith("### "):
            flush_paragraph(paragraph, story, styles)
            flush_bullets()
            story.append(Paragraph(inline_markup(line[4:].strip()), styles["h3"]))
        elif line.startswith("- "):
            flush_paragraph(paragraph, story, styles)
            item = Paragraph(inline_markup(line[2:].strip()), styles["bullet"])
            bullets.append(ListItem(item, leftIndent=8))
        elif re.match(r"^\d+\. ", line):
            flush_paragraph(paragraph, story, styles)
            text = re.sub(r"^\d+\. ", "", line)
            paragraph.append(text)
        else:
            paragraph.append(line)

    flush_paragraph(paragraph, story, styles)
    flush_bullets()
    flush_table()
    return story


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#d9e2ec"))
    canvas.line(2.1 * cm, 1.55 * cm, A4[0] - 2.1 * cm, 1.55 * cm)
    canvas.setFont("GuideCJK", 8)
    canvas.setFillColor(colors.HexColor("#627d98"))
    canvas.drawString(2.1 * cm, 1.1 * cm, "Codex Remote Workflow")
    canvas.drawRightString(A4[0] - 2.1 * cm, 1.1 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build() -> None:
    font, bold_font, mono_font = register_fonts()
    styles = make_styles(font, bold_font, mono_font)

    doc = SimpleDocTemplate(
        str(OUT),
        pagesize=A4,
        rightMargin=2.1 * cm,
        leftMargin=2.1 * cm,
        topMargin=2.0 * cm,
        bottomMargin=2.0 * cm,
        title="本地 Clash + VS Code Remote-SSH + 远程服务器 Codex 工作流",
        author="Codex Remote Workflow Project",
    )

    story: list = []
    story.append(Paragraph("本地 Clash + VS Code Remote-SSH + 远程服务器 Codex 工作流", styles["title"]))
    story.append(
        Paragraph(
            "用 SSH 反向端口转发把远程服务器上的 Codex 接入本地可用代理",
            styles["subtitle"],
        )
    )
    story.append(Spacer(1, 0.45 * cm))
    if POSTER.exists():
        img = Image(str(POSTER), width=16.2 * cm, height=9.1 * cm)
        story.append(img)
    story.append(Spacer(1, 0.5 * cm))
    story.append(
        Table(
            [
                [
                    Paragraph("<b>核心链路</b>", styles["table_cell"]),
                    Paragraph("本地 Clash 127.0.0.1:7890 -> SSH RemoteForward -> 远程 127.0.0.1:9999 -> Codex", styles["table_cell"]),
                ],
                [
                    Paragraph("<b>目标服务器</b>", styles["table_cell"]),
                    Paragraph("remoteuser@203.0.113.10，SSH 别名 server-codex-example", styles["table_cell"]),
                ],
                [
                    Paragraph("<b>使用入口</b>", styles["table_cell"]),
                    Paragraph("VS Code Remote-SSH、远程 Codex 插件、远程 codex CLI", styles["table_cell"]),
                ],
            ],
            colWidths=[3.2 * cm, 13.0 * cm],
            hAlign="LEFT",
            style=[
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5df")),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e6f4f1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ],
        )
    )
    story.append(PageBreak())
    story.extend(parse_markdown(DOC.read_text(encoding="utf-8"), styles))

    doc.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    build()

