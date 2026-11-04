#!/usr/bin/env /usr/bin/python3
"""Build the final DOCX/PDF through LibreOffice Writer's UNO API."""

from __future__ import annotations

import os
import re
import shutil
import socket
import struct
import subprocess
import tempfile
import time
from pathlib import Path

import uno


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "docs" / "report" / "final_report_content.md"
DOCX_OUTPUT = ROOT / "FINAL_REPORT.docx"
PDF_OUTPUT = ROOT / "FINAL_REPORT.pdf"
PASS1_DOCX = Path("/tmp/FINAL_REPORT_pass1.docx")
PASS1_PDF = Path("/tmp/FINAL_REPORT_pass1.pdf")
PASS2_DOCX = Path("/tmp/FINAL_REPORT_pass2.docx")
PASS2_PDF = Path("/tmp/FINAL_REPORT_pass2.pdf")

PAGE_BEFORE = uno.Enum("com.sun.star.style.BreakType", "PAGE_BEFORE")
PARAGRAPH_BREAK = uno.getConstantByName("com.sun.star.text.ControlCharacter.PARAGRAPH_BREAK")
AS_CHARACTER = uno.Enum("com.sun.star.text.TextContentAnchorType", "AS_CHARACTER")
CENTER = 3
LEFT = 0
JUSTIFY = 2


def property_value(name, value):
    item = uno.createUnoStruct("com.sun.star.beans.PropertyValue")
    item.Name = name
    item.Value = value
    return item


def png_dimensions(path: Path) -> tuple[int, int]:
    with path.open("rb") as source:
        header = source.read(24)
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a PNG image: {path}")
    return struct.unpack(">II", header[16:24])


def find_style(styles, candidates: tuple[str, ...]):
    names = set(styles.getElementNames())
    for name in candidates:
        if name in names:
            return styles.getByName(name), name
    raise RuntimeError(f"None of the styles exist: {candidates}")


def configure_styles(doc):
    families = doc.StyleFamilies
    paragraphs = families.getByName("ParagraphStyles")
    pages = families.getByName("PageStyles")

    standard, standard_name = find_style(
        paragraphs, ("Standard", "Default Paragraph Style")
    )
    standard.CharFontName = "Times New Roman"
    standard.CharFontNameAsian = "Times New Roman"
    standard.CharHeight = 13.0
    standard.CharHeightAsian = 13.0
    standard.CharWeight = 100.0
    standard.CharPosture = uno.Enum("com.sun.star.awt.FontSlant", "NONE")
    standard.ParaAdjust = JUSTIFY
    standard.ParaFirstLineIndent = 1000
    standard.ParaTopMargin = 0
    standard.ParaBottomMargin = 80
    line_spacing = uno.createUnoStruct("com.sun.star.style.LineSpacing")
    line_spacing.Mode = 0
    line_spacing.Height = 130
    standard.ParaLineSpacing = line_spacing

    heading1, heading1_name = find_style(paragraphs, ("Heading 1",))
    heading1.CharFontName = "Times New Roman"
    heading1.CharFontNameAsian = "Times New Roman"
    heading1.CharHeight = 16.0
    heading1.CharWeight = 150.0
    heading1.ParaAdjust = CENTER
    heading1.ParaTopMargin = 0
    heading1.ParaBottomMargin = 550
    heading1.ParaKeepTogether = True
    heading1.ParaSplit = False

    heading2, heading2_name = find_style(paragraphs, ("Heading 2",))
    heading2.CharFontName = "Times New Roman"
    heading2.CharFontNameAsian = "Times New Roman"
    heading2.CharHeight = 14.0
    heading2.CharWeight = 150.0
    heading2.ParaAdjust = LEFT
    heading2.ParaTopMargin = 320
    heading2.ParaBottomMargin = 150
    heading2.ParaKeepTogether = True
    heading2.ParaSplit = False

    heading3, heading3_name = find_style(paragraphs, ("Heading 3",))
    heading3.CharFontName = "Times New Roman"
    heading3.CharFontNameAsian = "Times New Roman"
    heading3.CharHeight = 13.0
    heading3.CharWeight = 150.0
    heading3.CharPosture = uno.Enum("com.sun.star.awt.FontSlant", "NONE")
    heading3.ParaTopMargin = 240
    heading3.ParaBottomMargin = 120
    heading3.ParaKeepTogether = True

    # A compact TOC leaves room for Writer's required trailing paragraph.
    if paragraphs.hasByName("Contents Heading"):
        toc_heading = paragraphs.getByName("Contents Heading")
        toc_heading.CharFontName = "Times New Roman"
        toc_heading.CharHeight = 16.0
        toc_heading.CharWeight = 150.0
        toc_heading.ParaAdjust = CENTER
        toc_heading.ParaFirstLineIndent = 0
    for name in ("Contents 1", "Contents 2"):
        if paragraphs.hasByName(name):
            toc_style = paragraphs.getByName(name)
            toc_style.CharFontName = "Times New Roman"
            toc_style.CharHeight = 11.0
            toc_style.ParaTopMargin = 0
            toc_style.ParaBottomMargin = 30
            spacing = uno.createUnoStruct("com.sun.star.style.LineSpacing")
            spacing.Mode = 0
            spacing.Height = 115
            toc_style.ParaLineSpacing = spacing

    caption, caption_name = find_style(paragraphs, ("Caption",))
    caption.CharFontName = "Times New Roman"
    caption.CharFontNameAsian = "Times New Roman"
    caption.CharHeight = 12.0
    caption.CharPosture = uno.Enum("com.sun.star.awt.FontSlant", "ITALIC")
    caption.ParaAdjust = CENTER
    caption.ParaFirstLineIndent = 0
    caption.ParaTopMargin = 90
    caption.ParaBottomMargin = 170
    caption.ParaKeepTogether = True

    page_style, page_style_name = find_style(
        pages, ("Default Page Style", "Standard")
    )
    page_style.IsLandscape = False
    page_style.Width = 21000
    page_style.Height = 29700
    page_style.LeftMargin = 3500
    page_style.RightMargin = 2000
    page_style.TopMargin = 2200
    page_style.BottomMargin = 2200
    page_style.HeaderIsOn = False
    page_style.FooterIsOn = True
    page_style.HeaderHeight = 900
    page_style.FooterHeight = 900
    page_style.HeaderBodyDistance = 300
    page_style.FooterBodyDistance = 300

    first_page, first_page_name = find_style(pages, ("First Page",))
    first_page.IsLandscape = False
    first_page.Width = 21000
    first_page.Height = 29700
    first_page.LeftMargin = 3500
    first_page.RightMargin = 2000
    first_page.TopMargin = 2200
    first_page.BottomMargin = 2200
    first_page.HeaderIsOn = False
    first_page.FooterIsOn = False

    return {
        "standard": standard_name,
        "heading1": heading1_name,
        "heading2": heading2_name,
        "heading3": heading3_name,
        "caption": caption_name,
        "page": page_style_name,
        "first_page": first_page_name,
    }


class Writer:
    def __init__(self, doc, style_names):
        self.doc = doc
        self.text = doc.Text
        self.styles = style_names
        self.figure_captions: list[str] = []
        self.table_captions: list[str] = []

    def cursor(self):
        return self.text.createTextCursorByRange(self.text.End)

    def paragraph(
        self,
        content: str = "",
        style: str | None = None,
        align: int | None = None,
        bold: bool | None = None,
        italic: bool | None = None,
        size: float | None = None,
        first_indent: int | None = None,
        top: int | None = None,
        bottom: int | None = None,
        keep: bool = False,
        page_before: bool = False,
        page_style: str | None = None,
    ):
        cursor = self.cursor()
        # A cursor at document end inherits direct formatting from the preceding
        # caption/code/paragraph. Clear it before applying the requested style.
        for name in (
            "CharFontName", "CharFontNameAsian", "CharHeight", "CharHeightAsian",
            "CharWeight", "CharPosture", "ParaAdjust", "ParaFirstLineIndent",
            "ParaLeftMargin", "ParaRightMargin", "ParaTopMargin", "ParaBottomMargin",
            "ParaBackColor", "ParaKeepTogether", "ParaSplit", "BreakType",
        ):
            cursor.setPropertyToDefault(name)
        cursor.ParaStyleName = style or self.styles["standard"]
        if align is not None:
            cursor.ParaAdjust = align
        if bold is not None:
            cursor.CharWeight = 150.0 if bold else 100.0
        if italic is not None:
            cursor.CharPosture = uno.Enum(
                "com.sun.star.awt.FontSlant", "ITALIC" if italic else "NONE"
            )
        if size is not None:
            cursor.CharHeight = size
            cursor.CharHeightAsian = size
        if first_indent is not None:
            cursor.ParaFirstLineIndent = first_indent
        if top is not None:
            cursor.ParaTopMargin = top
        if bottom is not None:
            cursor.ParaBottomMargin = bottom
        if keep:
            cursor.ParaKeepTogether = True
            cursor.ParaSplit = False
        if page_before:
            cursor.BreakType = PAGE_BEFORE
        if page_style:
            cursor.PageDescName = page_style
        base_weight = cursor.CharWeight
        for part in re.split(r"(\*\*.+?\*\*)", content):
            emphasized = part.startswith("**") and part.endswith("**")
            cursor.CharWeight = 150.0 if emphasized else base_weight
            self.text.insertString(cursor, part[2:-2] if emphasized else part, False)
        cursor.CharWeight = base_weight
        self.text.insertControlCharacter(cursor, PARAGRAPH_BREAK, False)

    def page_break(self, page_style: str | None = None):
        self.paragraph("", page_before=True, page_style=page_style, bottom=0)

    def heading(self, content: str, level: int):
        self.paragraph(
            content,
            style=self.styles[f"heading{level}"],
            page_before=(level == 1),
            first_indent=0,
            keep=True,
        )

    def code(self, lines: list[str]):
        content = "\n".join(lines)
        cursor = self.cursor()
        cursor.ParaStyleName = self.styles["standard"]
        cursor.CharFontName = "Liberation Mono"
        cursor.CharFontNameAsian = "Liberation Mono"
        cursor.CharHeight = 10.0
        cursor.CharHeightAsian = 10.0
        cursor.CharWeight = 100.0
        cursor.CharPosture = uno.Enum("com.sun.star.awt.FontSlant", "NONE")
        cursor.ParaAdjust = LEFT
        cursor.ParaFirstLineIndent = 0
        cursor.ParaLeftMargin = 650
        cursor.ParaRightMargin = 350
        cursor.ParaTopMargin = 130
        cursor.ParaBottomMargin = 180
        cursor.ParaBackColor = 0xF2F4F7
        cursor.ParaKeepTogether = True
        self.text.insertString(cursor, content, False)
        self.text.insertControlCharacter(cursor, PARAGRAPH_BREAK, False)

    def equation(self, content: str):
        self.paragraph(
            content,
            align=CENTER,
            italic=True,
            size=13.0,
            first_indent=0,
            top=120,
            bottom=160,
            keep=True,
        )

    def image(self, caption: str, path: Path, width_cm: float):
        if not path.is_file():
            raise FileNotFoundError(path)
        pixel_width, pixel_height = png_dimensions(path)
        # Preserve the established figure scale and aspect ratio.
        width = int(width_cm * 1000)
        height = int(width * pixel_height / pixel_width)
        max_height = 18500
        if height > max_height:
            height = max_height
            width = int(height * pixel_width / pixel_height)
        cursor = self.cursor()
        cursor.ParaStyleName = self.styles["standard"]
        cursor.ParaAdjust = CENTER
        cursor.ParaFirstLineIndent = 0
        cursor.ParaKeepTogether = True
        graphic = self.doc.createInstance("com.sun.star.text.TextGraphicObject")
        graphic.GraphicURL = uno.systemPathToFileUrl(str(path.resolve()))
        graphic.AnchorType = AS_CHARACTER
        graphic.Width = width
        graphic.Height = height
        self.text.insertTextContent(cursor, graphic, False)
        self.text.insertControlCharacter(cursor, PARAGRAPH_BREAK, False)
        self.paragraph(
            caption,
            style=self.styles["caption"],
            align=CENTER,
            first_indent=0,
            keep=True,
        )
        self.figure_captions.append(caption)

    def table(self, caption: str, rows: list[list[str]]):
        if not rows or not rows[0]:
            raise ValueError("Empty table")
        columns = len(rows[0])
        if any(len(row) != columns for row in rows):
            raise ValueError(f"Inconsistent table: {caption}")
        self.paragraph(
            caption,
            style=self.styles["caption"],
            align=CENTER,
            bold=True,
            italic=False,
            first_indent=0,
            bottom=100,
            keep=True,
        )
        table = self.doc.createInstance("com.sun.star.text.TextTable")
        table.initialize(len(rows), columns)
        table.IsWidthRelative = True
        table.RelativeWidth = 100
        # All report tables are shorter than a page. Keep rows and captions
        # together rather than splitting a channel description or final test row.
        table.Split = False
        if len(rows) > 1:
            # Các phiên bản LibreOffice khác nhau không nhất quán về thời điểm
            # cho phép truy cập thuộc tính HeaderRowCount. RepeatHeadline vẫn
            # bảo đảm hàng tiêu đề được lặp lại khi bảng sang trang.
            table.RepeatHeadline = True
        cursor = self.cursor()
        self.text.insertTextContent(cursor, table, False)
        # TableBorder2 chỉ khả dụng ổn định sau khi TextTable đã được chèn vào
        # tài liệu. Nếu một bản LibreOffice không hỗ trợ thuộc tính này, kiểu
        # bảng mặc định vẫn cung cấp đường lưới hiển thị được.
        try:
            line = uno.createUnoStruct("com.sun.star.table.BorderLine2")
            line.Color = 0x7F8C9A
            line.LineWidth = 18
            border = table.getPropertyValue("TableBorder2")
            border.TopLine = line
            border.BottomLine = line
            border.LeftLine = line
            border.RightLine = line
            border.HorizontalLine = line
            border.VerticalLine = line
            border.IsTopLineValid = True
            border.IsBottomLineValid = True
            border.IsLeftLineValid = True
            border.IsRightLineValid = True
            border.IsHorizontalLineValid = True
            border.IsVerticalLineValid = True
            table.setPropertyValue("TableBorder2", border)
        except Exception:
            pass
        for row_index, row in enumerate(rows):
            for column_index, value in enumerate(row):
                cell_name = f"{chr(ord('A') + column_index)}{row_index + 1}"
                cell = table.getCellByName(cell_name)
                cell.String = value
                if row_index == 0:
                    cell.BackColor = 0xD9EAF7
                cell_cursor = cell.createTextCursor()
                cell_cursor.CharFontName = "Times New Roman"
                cell_cursor.CharFontNameAsian = "Times New Roman"
                cell_cursor.CharHeight = 11.5
                cell_cursor.CharHeightAsian = cell_cursor.CharHeight
                cell_cursor.CharWeight = 150.0 if row_index == 0 else 100.0
                cell_cursor.ParaAdjust = CENTER if row_index == 0 else LEFT
                cell_cursor.ParaFirstLineIndent = 0
                cell_cursor.ParaTopMargin = 30
                cell_cursor.ParaBottomMargin = 30
        self.text.insertControlCharacter(self.cursor(), PARAGRAPH_BREAK, False)
        self.table_captions.append(caption)


def configure_header_footer(doc, style_names):
    pages = doc.StyleFamilies.getByName("PageStyles")
    page_style = pages.getByName(style_names["page"])
    footer = page_style.FooterText
    footer_cursor = footer.createTextCursor()
    footer_cursor.ParaAdjust = CENTER
    footer_cursor.CharFontName = "Times New Roman"
    footer_cursor.CharHeight = 11.0
    field = doc.createInstance("com.sun.star.text.TextField.PageNumber")
    field.NumberingType = uno.getConstantByName(
        "com.sun.star.style.NumberingType.ARABIC"
    )
    footer.insertTextContent(footer_cursor, field, False)


def parse_source() -> tuple[list[dict], list[str], list[str]]:
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    blocks: list[dict] = []
    figures: list[str] = []
    tables: list[str] = []
    index = 0
    pending_table_caption = None
    while index < len(lines):
        line = lines[index].rstrip()
        if not line:
            index += 1
            continue
        if line.startswith("- "):
            blocks.append({"type": "bullet", "text": line[2:]})
            index += 1
            continue
        if line.startswith("# "):
            blocks.append({"type": "heading", "level": 1, "text": line[2:]})
            index += 1
            continue
        if line.startswith("## "):
            blocks.append({"type": "heading", "level": 2, "text": line[3:]})
            index += 1
            continue
        if line.startswith("### "):
            blocks.append({"type": "heading", "level": 3, "text": line[4:]})
            index += 1
            continue
        if line.startswith("EQ: "):
            blocks.append({"type": "equation", "text": line[4:]})
            index += 1
            continue
        if line == "CODE:":
            code_lines = []
            index += 1
            while index < len(lines) and lines[index].strip():
                code_lines.append(lines[index].rstrip())
                index += 1
            blocks.append({"type": "code", "lines": code_lines})
            continue
        if line.startswith("TABLECAP: "):
            pending_table_caption = line[len("TABLECAP: "):]
            tables.append(pending_table_caption)
            index += 1
            continue
        image_match = re.fullmatch(r"!\[(.+)]\((.+)\)\{width=([0-9.]+)}", line)
        if image_match:
            caption, path, width = image_match.groups()
            blocks.append(
                {
                    "type": "image",
                    "caption": caption,
                    "path": ROOT / path,
                    "width": float(width),
                }
            )
            figures.append(caption)
            index += 1
            continue
        if line.startswith("|"):
            if pending_table_caption is None:
                raise ValueError(f"Table without TABLECAP before line {index + 1}")
            table_lines = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                table_lines.append(lines[index].strip())
                index += 1
            parsed = []
            for table_line in table_lines:
                cells = [cell.strip() for cell in table_line.strip("|").split("|")]
                if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
                    continue
                parsed.append(cells)
            blocks.append(
                {"type": "table", "caption": pending_table_caption, "rows": parsed}
            )
            pending_table_caption = None
            continue

        paragraph_lines = [line]
        index += 1
        while index < len(lines) and lines[index].strip():
            candidate = lines[index].rstrip()
            if (
                candidate.startswith(("# ", "## ", "### ", "EQ: ", "TABLECAP: ", "![", "- "))
                or candidate == "CODE:"
                or candidate.startswith("|")
            ):
                break
            paragraph_lines.append(candidate)
            index += 1
        blocks.append({"type": "paragraph", "text": " ".join(paragraph_lines)})
    return blocks, figures, tables


def add_front_matter(writer: Writer, figures, tables, page_map):
    # Cover
    writer.paragraph(
        "[TÊN TRƯỜNG / CƠ SỞ ĐÀO TẠO]",
        align=CENTER,
        bold=True,
        size=14,
        first_indent=0,
        page_style=writer.styles["first_page"],
        bottom=140,
    )
    writer.paragraph(
        "[KHOA / VIỆN / BỘ MÔN]",
        align=CENTER,
        bold=True,
        size=13,
        first_indent=0,
        bottom=1700,
    )
    writer.paragraph(
        "BÁO CÁO CUỐI KỲ\nHỌC PHẦN LẬP TRÌNH SONG SONG",
        align=CENTER,
        bold=True,
        size=16,
        first_indent=0,
        bottom=850,
    )
    writer.paragraph(
        "SONG SONG HÓA MÃ HÓA VÀ GIẢI MÃ ẢNH\n"
        "BẰNG AES SỬ DỤNG OPENMP",
        align=CENTER,
        bold=True,
        size=20,
        first_indent=0,
        bottom=1600,
    )
    writer.paragraph(
        "Học viên: [HỌ VÀ TÊN HỌC VIÊN]\n"
        "Mã học viên: [MÃ HỌC VIÊN]\n"
        "Lớp: [LỚP]\n"
        "Giảng viên: [GIẢNG VIÊN]",
        align=LEFT,
        size=13,
        first_indent=0,
        top=700,
        bottom=1500,
    )
    writer.paragraph(
        "[ĐỊA ĐIỂM], 2026",
        align=CENTER,
        bold=True,
        size=13,
        first_indent=0,
    )

    # Minimal front matter: cover and automatic table of contents only.
    writer.page_break(writer.styles["page"])
    cursor = writer.cursor()
    toc = writer.doc.createInstance("com.sun.star.text.ContentIndex")
    toc.Title = "MỤC LỤC"
    toc.CreateFromOutline = True
    toc.Level = 2
    writer.text.insertTextContent(cursor, toc, False)


def add_content(writer: Writer, blocks: list[dict]):
    for block in blocks:
        kind = block["type"]
        if kind == "heading":
            writer.heading(block["text"], block["level"])
        elif kind == "paragraph":
            writer.paragraph(block["text"])
        elif kind == "bullet":
            writer.paragraph("• " + block["text"], first_indent=0, bottom=80)
        elif kind == "equation":
            writer.equation(block["text"])
        elif kind == "code":
            writer.code(block["lines"])
        elif kind == "image":
            writer.image(block["caption"], block["path"], block["width"])
        elif kind == "table":
            writer.table(block["caption"], block["rows"])
        else:
            raise ValueError(kind)


def update_indexes(doc):
    indexes = doc.DocumentIndexes
    for index in range(indexes.Count):
        indexes.getByIndex(index).update()


def store_document(doc, docx_path: Path, pdf_path: Path):
    for path in (docx_path, pdf_path):
        if path.exists():
            path.unlink()
    update_indexes(doc)
    doc.storeAsURL(
        uno.systemPathToFileUrl(str(docx_path.resolve())),
        (property_value("FilterName", "Office Open XML Text"),),
    )
    update_indexes(doc)
    doc.storeToURL(
        uno.systemPathToFileUrl(str(pdf_path.resolve())),
        (
            property_value("FilterName", "writer_pdf_Export"),
            property_value("Overwrite", True),
        ),
    )


def build_document(desktop, blocks, figures, tables, page_map, docx_path, pdf_path):
    doc = desktop.loadComponentFromURL("private:factory/swriter", "_blank", 0, ())
    style_names = configure_styles(doc)
    configure_header_footer(doc, style_names)
    writer = Writer(doc, style_names)
    add_front_matter(writer, figures, tables, page_map)
    add_content(writer, blocks)
    store_document(doc, docx_path, pdf_path)
    doc.close(True)


def pdf_page_count(path: Path) -> int:
    output = subprocess.check_output(["pdfinfo", str(path)], text=True)
    match = re.search(r"^Pages:\s+(\d+)$", output, re.MULTILINE)
    if not match:
        raise RuntimeError("Cannot determine PDF page count")
    return int(match.group(1))


def caption_prefix(caption: str) -> str:
    match = re.match(r"((?:Hình|Bảng)\s+\d+\.\d+\.)", caption)
    return match.group(1) if match else caption[:40]


def locate_captions(pdf_path: Path, captions: list[str]) -> dict[str, int]:
    # Match full captions so a later prose reference cannot move the page number.
    normalized_captions = {caption: " ".join(caption.split()) for caption in captions}
    found: dict[str, int] = {}
    for page in range(1, pdf_page_count(pdf_path) + 1):
        result = subprocess.run(
            ["pdftotext", "-f", str(page), "-l", str(page), str(pdf_path), "-"],
            check=True,
            capture_output=True,
            text=True,
        )
        normalized = " ".join(result.stdout.split())
        for caption, full_caption in normalized_captions.items():
            if full_caption in normalized:
                # Chú thích xuất hiện một lần trong danh mục và một lần tại
                # nội dung. Giữ lần xuất hiện cuối để lấy đúng trang nội dung.
                found[caption] = page
    remaining = set(captions) - set(found)
    if remaining:
        raise RuntimeError(
            "Cannot locate captions in first-pass PDF: "
            + ", ".join(caption_prefix(item) for item in remaining)
        )
    return found


def start_office():
    profile = Path(tempfile.mkdtemp(prefix="ltss2-lo-profile-"))
    port = 21000 + os.getpid() % 1000
    accept = f"socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext"
    command = [
        "libreoffice",
        "--headless",
        "--nologo",
        "--nodefault",
        "--norestore",
        "--nofirststartwizard",
        f"-env:UserInstallation={uno.systemPathToFileUrl(str(profile))}",
        f"--accept={accept}",
    ]
    process = subprocess.Popen(
        command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    local_context = uno.getComponentContext()
    resolver = local_context.ServiceManager.createInstanceWithContext(
        "com.sun.star.bridge.UnoUrlResolver", local_context
    )
    context = None
    for _ in range(60):
        if process.poll() is not None:
            raise RuntimeError("LibreOffice terminated before accepting UNO connection")
        try:
            context = resolver.resolve(
                f"uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext"
            )
            break
        except Exception:
            time.sleep(0.25)
    if context is None:
        process.terminate()
        raise RuntimeError("Could not connect to LibreOffice UNO")
    desktop = context.ServiceManager.createInstanceWithContext(
        "com.sun.star.frame.Desktop", context
    )
    return process, profile, desktop


def main() -> int:
    blocks, figures, tables = parse_source()
    process, profile, desktop = start_office()
    try:
        build_document(
            desktop, blocks, figures, tables, {}, PASS1_DOCX, PASS1_PDF
        )
        page_map = locate_captions(PASS1_PDF, figures + tables)
        build_document(
            desktop,
            blocks,
            figures,
            tables,
            page_map,
            PASS2_DOCX,
            PASS2_PDF,
        )
        final_map = locate_captions(PASS2_PDF, figures + tables)
        if final_map != page_map:
            raise RuntimeError("Figure/table list page numbers changed between passes")
        if pdf_page_count(PASS2_PDF) > 30:
            raise RuntimeError("Final report exceeds the absolute 30-page limit")
        # Publish the pair only after both builds and caption checks succeed.
        shutil.copy2(PASS2_DOCX, DOCX_OUTPUT)
        shutil.copy2(PASS2_PDF, PDF_OUTPUT)
    finally:
        try:
            desktop.terminate()
        except Exception:
            pass
        process.wait(timeout=15)
        shutil.rmtree(profile, ignore_errors=True)

    pages = pdf_page_count(PDF_OUTPUT)
    print(f"DOCX: {DOCX_OUTPUT}")
    print(f"PDF: {PDF_OUTPUT}")
    print(f"Pages: {pages}")
    chapters = sum(b['type'] == 'heading' and b['level'] == 1 and b['text'].startswith('CHƯƠNG ') for b in blocks)
    print(f"Chapters: {chapters}")
    print(f"Figures: {len(figures)}")
    print(f"Tables: {len(tables)}")
    references = sum(b['type'] == 'paragraph' and bool(re.match(r'^\[\d+\]', b['text'])) for b in blocks)
    print(f"References: {references}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
