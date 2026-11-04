#!/usr/bin/env /usr/bin/python3
"""Generate the compact Vietnamese visual explanation as DOCX and PDF."""

from __future__ import annotations

import os
import re
import shutil
import struct
import subprocess
import tempfile
import time
from pathlib import Path

import uno


ROOT = Path(__file__).resolve().parents[2]
DOCX_OUTPUT = ROOT / "Project_Visual_Explanation_AES_OpenMP.docx"
PDF_OUTPUT = ROOT / "Project_Visual_Explanation_AES_OpenMP.pdf"
VISUAL = ROOT / "docs" / "report" / "visual_assets"
REPORT_ASSETS = ROOT / "docs" / "report" / "assets"

PARAGRAPH_BREAK = uno.getConstantByName("com.sun.star.text.ControlCharacter.PARAGRAPH_BREAK")
PAGE_BEFORE = uno.Enum("com.sun.star.style.BreakType", "PAGE_BEFORE")
AS_CHARACTER = uno.Enum("com.sun.star.text.TextContentAnchorType", "AS_CHARACTER")
CENTER = 3
LEFT = 0
JUSTIFY = 2

FIGURE_COUNT = 10
TABLE_COUNT = 9


def property_value(name, value):
    item = uno.createUnoStruct("com.sun.star.beans.PropertyValue")
    item.Name = name
    item.Value = value
    return item


def png_dimensions(path: Path) -> tuple[int, int]:
    with path.open("rb") as source:
        header = source.read(24)
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a PNG: {path}")
    return struct.unpack(">II", header[16:24])


def find_style(styles, names):
    available = set(styles.getElementNames())
    for name in names:
        if name in available:
            return styles.getByName(name), name
    raise RuntimeError(f"Missing style: {names}")


def configure_styles(doc):
    families = doc.StyleFamilies
    paragraphs = families.getByName("ParagraphStyles")
    pages = families.getByName("PageStyles")

    standard, standard_name = find_style(paragraphs, ("Standard", "Default Paragraph Style"))
    standard.CharFontName = "Times New Roman"
    standard.CharFontNameAsian = "Times New Roman"
    standard.CharHeight = 13.0
    standard.CharHeightAsian = 13.0
    standard.ParaAdjust = JUSTIFY
    standard.ParaFirstLineIndent = 650
    standard.ParaTopMargin = 0
    standard.ParaBottomMargin = 70
    spacing = uno.createUnoStruct("com.sun.star.style.LineSpacing")
    spacing.Mode = 0
    spacing.Height = 130
    standard.ParaLineSpacing = spacing

    heading1, heading1_name = find_style(paragraphs, ("Heading 1",))
    heading1.CharFontName = "Times New Roman"
    heading1.CharFontNameAsian = "Times New Roman"
    heading1.CharHeight = 16.0
    heading1.CharHeightAsian = 16.0
    heading1.CharWeight = 150.0
    heading1.ParaAdjust = CENTER
    heading1.ParaTopMargin = 0
    heading1.ParaBottomMargin = 230
    heading1.ParaFirstLineIndent = 0
    heading1.ParaKeepTogether = True

    heading2, heading2_name = find_style(paragraphs, ("Heading 2",))
    heading2.CharFontName = "Times New Roman"
    heading2.CharFontNameAsian = "Times New Roman"
    heading2.CharHeight = 14.0
    heading2.CharHeightAsian = 14.0
    heading2.CharWeight = 150.0
    heading2.ParaTopMargin = 110
    heading2.ParaBottomMargin = 90
    heading2.ParaFirstLineIndent = 0
    heading2.ParaKeepTogether = True

    caption, caption_name = find_style(paragraphs, ("Caption",))
    caption.CharFontName = "Times New Roman"
    caption.CharFontNameAsian = "Times New Roman"
    caption.CharHeight = 10.5
    caption.CharHeightAsian = 10.5
    caption.CharPosture = uno.Enum("com.sun.star.awt.FontSlant", "ITALIC")
    caption.ParaAdjust = CENTER
    caption.ParaFirstLineIndent = 0
    caption.ParaTopMargin = 40
    caption.ParaBottomMargin = 80
    caption.ParaKeepTogether = True

    page, page_name = find_style(pages, ("Default Page Style", "Standard"))
    page.IsLandscape = False
    page.Width = 21000
    page.Height = 29700
    page.LeftMargin = 3000
    page.RightMargin = 2000
    page.TopMargin = 2000
    page.BottomMargin = 2000
    page.HeaderIsOn = True
    page.FooterIsOn = True
    page.HeaderHeight = 720
    page.FooterHeight = 720
    page.HeaderBodyDistance = 220
    page.FooterBodyDistance = 220

    return {
        "standard": standard_name,
        "heading1": heading1_name,
        "heading2": heading2_name,
        "caption": caption_name,
        "page": page_name,
    }


def configure_header_footer(doc, style_names):
    pages = doc.StyleFamilies.getByName("PageStyles")
    page = pages.getByName(style_names["page"])
    header = page.HeaderText
    cursor = header.createTextCursor()
    cursor.ParaAdjust = CENTER
    cursor.CharFontName = "Times New Roman"
    cursor.CharHeight = 9.0
    header.insertString(cursor, "GIẢI THÍCH TRỰC QUAN — AES-CTR SONG SONG BẰNG OPENMP", False)
    footer = page.FooterText
    cursor = footer.createTextCursor()
    cursor.ParaAdjust = CENTER
    cursor.CharFontName = "Times New Roman"
    cursor.CharHeight = 10.5
    field = doc.createInstance("com.sun.star.text.TextField.PageNumber")
    field.NumberingType = uno.getConstantByName("com.sun.star.style.NumberingType.ARABIC")
    footer.insertTextContent(cursor, field, False)


class Writer:
    def __init__(self, doc, styles):
        self.doc = doc
        self.text = doc.Text
        self.styles = styles

    def cursor(self):
        return self.text.createTextCursorByRange(self.text.End)

    def paragraph(
        self,
        content="",
        *,
        style=None,
        align=None,
        bold=None,
        italic=None,
        size=None,
        indent=None,
        top=None,
        bottom=None,
        keep=False,
        page_before=False,
        color=None,
    ):
        cursor = self.cursor()
        cursor.ParaStyleName = style or self.styles["standard"]
        if align is not None:
            cursor.ParaAdjust = align
        if bold is not None:
            cursor.CharWeight = 150.0 if bold else 100.0
        if italic is not None:
            cursor.CharPosture = uno.Enum("com.sun.star.awt.FontSlant", "ITALIC" if italic else "NONE")
        if size is not None:
            cursor.CharHeight = size
            cursor.CharHeightAsian = size
        if indent is not None:
            cursor.ParaFirstLineIndent = indent
        if top is not None:
            cursor.ParaTopMargin = top
        if bottom is not None:
            cursor.ParaBottomMargin = bottom
        if keep:
            cursor.ParaKeepTogether = True
            cursor.ParaSplit = False
        if page_before:
            cursor.BreakType = PAGE_BEFORE
        if color is not None:
            cursor.CharColor = color
        self.text.insertString(cursor, content, False)
        self.text.insertControlCharacter(cursor, PARAGRAPH_BREAK, False)

    def page_break(self):
        self.paragraph("", page_before=True, bottom=0)

    def title(self, text):
        self.paragraph(text, style=self.styles["heading1"], indent=0, keep=True)

    def heading(self, text):
        self.paragraph(text, style=self.styles["heading2"], indent=0, keep=True)

    def code(self, text, size=9.0):
        cursor = self.cursor()
        cursor.ParaStyleName = self.styles["standard"]
        cursor.CharFontName = "Liberation Mono"
        cursor.CharHeight = size
        cursor.CharHeightAsian = size
        cursor.ParaAdjust = LEFT
        cursor.ParaFirstLineIndent = 0
        cursor.ParaLeftMargin = 450
        cursor.ParaRightMargin = 250
        cursor.ParaTopMargin = 60
        cursor.ParaBottomMargin = 90
        cursor.ParaBackColor = 0xF1F3F5
        cursor.ParaKeepTogether = True
        self.text.insertString(cursor, text, False)
        self.text.insertControlCharacter(cursor, PARAGRAPH_BREAK, False)

    def image(self, path: Path, width_cm: float, caption: str):
        if not path.is_file():
            raise FileNotFoundError(path)
        pixel_width, pixel_height = png_dimensions(path)
        width = int(width_cm * 1000)
        height = int(width * pixel_height / pixel_width)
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
        self.paragraph(caption, style=self.styles["caption"], align=CENTER, indent=0, keep=True)

    def table(self, caption: str, rows, font_size=10.0, header=True):
        self.paragraph(caption, align=CENTER, bold=True, size=10.5, indent=0, bottom=55, keep=True)
        columns = len(rows[0])
        table = self.doc.createInstance("com.sun.star.text.TextTable")
        table.initialize(len(rows), columns)
        table.IsWidthRelative = True
        table.RelativeWidth = 100
        table.Split = False
        self.text.insertTextContent(self.cursor(), table, False)
        try:
            line = uno.createUnoStruct("com.sun.star.table.BorderLine2")
            line.Color = 0x6E7781
            line.LineWidth = 15
            border = table.getPropertyValue("TableBorder2")
            for prop in ("TopLine", "BottomLine", "LeftLine", "RightLine", "HorizontalLine", "VerticalLine"):
                setattr(border, prop, line)
            for prop in ("IsTopLineValid", "IsBottomLineValid", "IsLeftLineValid", "IsRightLineValid", "IsHorizontalLineValid", "IsVerticalLineValid"):
                setattr(border, prop, True)
            table.setPropertyValue("TableBorder2", border)
        except Exception:
            pass
        for row_index, row in enumerate(rows):
            for column_index, value in enumerate(row):
                cell = table.getCellByName(f"{chr(65 + column_index)}{row_index + 1}")
                cell.String = str(value)
                if header and row_index == 0:
                    cell.BackColor = 0xD9EAF7
                cursor = cell.createTextCursor()
                cursor.CharFontName = "Times New Roman"
                cursor.CharFontNameAsian = "Times New Roman"
                cursor.CharHeight = font_size
                cursor.CharHeightAsian = font_size
                cursor.CharWeight = 150.0 if header and row_index == 0 else 100.0
                cursor.ParaAdjust = CENTER if header and row_index == 0 else LEFT
                cursor.ParaFirstLineIndent = 0
                cursor.ParaTopMargin = 20
                cursor.ParaBottomMargin = 20
        self.text.insertControlCharacter(self.cursor(), PARAGRAPH_BREAK, False)

    def callout(self, text, color=0xFFF1D6, font_size=12.5):
        table = self.doc.createInstance("com.sun.star.text.TextTable")
        table.initialize(1, 1)
        table.IsWidthRelative = True
        table.RelativeWidth = 96
        self.text.insertTextContent(self.cursor(), table, False)
        cell = table.getCellByName("A1")
        cell.String = text
        cell.BackColor = color
        cursor = cell.createTextCursor()
        cursor.CharFontName = "Times New Roman"
        cursor.CharFontNameAsian = "Times New Roman"
        cursor.CharHeight = font_size
        cursor.CharHeightAsian = font_size
        cursor.CharWeight = 150.0
        cursor.ParaAdjust = CENTER
        cursor.ParaFirstLineIndent = 0
        cursor.ParaTopMargin = 80
        cursor.ParaBottomMargin = 80
        self.text.insertControlCharacter(self.cursor(), PARAGRAPH_BREAK, False)


def page_1(w: Writer):
    w.paragraph("GIẢI THÍCH TRỰC QUAN", align=CENTER, bold=True, size=17, indent=0, top=180, bottom=80)
    w.paragraph("SONG SONG HÓA AES-CTR BẰNG OPENMP\nTRÊN DỮ LIỆU ẢNH RGB", align=CENTER, bold=True, size=20, indent=0, bottom=120)
    w.paragraph("Từ thuật toán tuần tự đến xử lý khối song song và đánh giá hiệu năng", align=CENTER, italic=True, size=13, indent=0, bottom=160)
    w.image(VISUAL / "overview_pipeline.png", 15.6, "Hình 1. Toàn bộ pipeline của dự án trong một sơ đồ")
    w.paragraph(
        "Dự án so sánh hai hiện thực cùng cho một phép biến đổi: V0 — AES-128-CTR tuần tự; "
        "V1 — AES-128-CTR dùng OpenMP. Hai biến thực nghiệm là kích thước dữ liệu và số luồng; "
        "điều kiện bắt buộc là ciphertext của V1 phải giống hệt V0.",
        indent=0,
    )
    w.callout("Ý TƯỞNG TRUNG TÂM\n1 iteration OpenMP = 1 khối AES-CTR độc lập = 16 byte", 0xFFF1D6, 14)


def page_2(w: Writer):
    w.title("1. AES-128 TRONG MỘT KHỐI 16 BYTE")
    w.callout("Kích thước khối: 128 bit = 16 byte    |    Khóa: 128 bit = 16 byte    |    Số vòng: 10", 0xD9EAF7, 12)
    w.image(REPORT_ASSETS / "aes_round_structure.png", 7.2, "Hình 2. Cấu trúc mã hóa một khối AES-128")
    w.table(
        "Bảng 1. Vai trò ngắn gọn của các phép biến đổi AES",
        [
            ["Bước", "Ý nghĩa trực quan"],
            ["SubBytes", "Thay từng byte bằng bảng thế phi tuyến S-box."],
            ["ShiftRows", "Dịch vòng các hàng để phân tán vị trí byte."],
            ["MixColumns", "Trộn bốn byte trong mỗi cột; vòng cuối không dùng."],
            ["AddRoundKey", "XOR trạng thái với khóa vòng được mở rộng từ khóa gốc."],
        ],
        9.7,
    )
    w.callout("KHÔNG SONG SONG HÓA BÊN TRONG MỘT KHỐI\nVòng 1 → vòng 2 → … → vòng 10 là chuỗi phụ thuộc tuần tự.", 0xFDE9E7, 12)


def page_3(w: Writer):
    w.title("2. CTR: BIẾN AES THÀNH CÁC KHỐI ĐỘC LẬP")
    w.callout("Counterᵢ = Counter₀ + i       Sᵢ = AESₖ(Counterᵢ)       Cᵢ = Pᵢ XOR Sᵢ\nGiải mã dùng lại cùng dòng khóa: Pᵢ = Cᵢ XOR Sᵢ", 0xE8F3EC, 12.5)
    w.image(REPORT_ASSETS / "ctr_parallel_workflow.png", 14.8, "Hình 3. Mỗi chỉ số khối sinh một counter và dòng khóa riêng")
    w.paragraph(
        "`make_counter(initial_counter, block_index)` cộng chỉ số khối vào toàn bộ counter 128 bit theo thứ tự byte lớn trước (big-endian). "
        "Vì Counterᵢ không cần kết quả của khối i−1, các cột trong hình có thể chạy đồng thời.",
        indent=0,
    )
    w.table(
        "Bảng 2. Vì sao dự án chọn CTR thay vì CBC cho mã hóa song song",
        [
            ["CTR", "CBC khi mã hóa"],
            ["Counterᵢ được tính trực tiếp từ i.", "Khối i cần ciphertext của khối i−1."],
            ["Các khối mã hóa độc lập.", "Tồn tại chuỗi phụ thuộc giữa các khối."],
        ],
        10.0,
    )
    w.callout("KHÔNG CÓ PHỤ THUỘC GIỮA BLOCK 0, 1, 2, 3, …", 0xFFF1D6, 12.5)


def page_4(w: Writer):
    w.title("3. V0 — VÒNG LẶP TUẦN TỰ LÀM GÌ?")
    w.image(VISUAL / "sequential_blocks.png", 15.0, "Hình 4. Một luồng xử lý B0, B1, B2… theo thứ tự")
    w.heading("Logic rút gọn từ `src/crypto/aes_ctr.cpp`")
    w.code(
        "for (std::size_t block_index = 0;\n"
        "     block_index < block_count; ++block_index) {\n"
        "    offset = block_index * 16;\n"
        "    counter = make_counter(initial_counter, block_index);\n"
        "    keystream = aes.encrypt_block(counter);\n"
        "    for (byte_index = 0; byte_index < bytes_in_block; ++byte_index)\n"
        "        output[offset + byte_index] =\n"
        "            input[offset + byte_index] ^ keystream[byte_index];\n"
        "}",
        9.3,
    )
    w.paragraph(
        "Mỗi lượt lặp xác định offset, tạo counter, mã hóa counter thành 16 byte dòng khóa rồi XOR các byte hợp lệ. "
        "Khối cuối có thể ngắn hơn 16 byte và không cần padding.",
        indent=0,
    )
    w.callout("V0 là baseline chính thức: T_seq.\nCùng thuật toán CTR; khác biệt duy nhất của V1 là cách phân phối các block_index.", 0xD9EAF7, 12)


def page_5(w: Writer):
    w.title("4. CHÍNH XÁC CÁI GÌ ĐƯỢC SONG SONG HÓA?")
    w.image(VISUAL / "exact_parallelization.png", 15.2, "Hình 5. Đơn vị song song là khối AES-CTR, không phải một vòng AES")
    w.table(
        "Bảng 3. Chuyển đổi vòng lặp trước và sau OpenMP",
        [
            ["TRƯỚC — V0", "SAU — V1"],
            ["for (block_index = 0;\n     block_index < block_count; ++block_index)\n    process_block(block_index);",
             "#pragma omp parallel … default(none)\n#pragma omp for schedule(static)\nfor (block_index = 0; …) process_block(block_index);"],
        ],
        8.8,
    )
    w.table(
        "Bảng 4. Phép so sánh trực quan với Gaussian Blur",
        [
            ["Gaussian Blur", "AES-CTR của dự án"],
            ["Chia ảnh theo hàng.", "Chia luồng byte theo khối 16 byte."],
            ["Chỉ số vòng lặp: y.", "Chỉ số vòng lặp: block_index."],
            ["Một iteration xử lý một hàng.", "Một iteration xử lý một khối AES-CTR."],
            ["Luồng xử lý các hàng khác nhau.", "Luồng xử lý các block_index khác nhau."],
        ],
        9.2,
    )
    w.callout("OpenMP không song song hóa AES bên trong một khối.\nOpenMP song song hóa nhiều lần mã hóa khối AES độc lập.", 0xFFF1D6, 12.5)


def page_6(w: Writer):
    w.title("5. OPENMP CHIA VIỆC VÀ PHẠM VI DỮ LIỆU")
    w.image(REPORT_ASSETS / "openmp_block_distribution.png", 14.8, "Hình 6. `schedule(static)` chia các iteration đều và liên tiếp")
    w.paragraph(
        "Khối lượng tính toán của mỗi iteration gần như giống nhau, nên lịch tĩnh (static schedule) có chi phí điều phối thấp. "
        "`num_threads(thread_count)` yêu cầu số luồng; runtime trả lại `actual_team_size` thực tế.",
        indent=0,
    )
    w.table(
        "Bảng 5. Dữ liệu dùng chung (shared) và dữ liệu riêng (private)",
        [
            ["Dữ liệu", "Phạm vi", "Lý do"],
            ["input", "shared, chỉ đọc", "Mọi luồng cùng đọc."],
            ["output", "shared", "Mỗi iteration ghi vùng riêng."],
            ["AES expanded key", "shared, chỉ đọc", "Bất biến sau constructor."],
            ["initial_counter", "shared, chỉ đọc", "Nguồn tạo Counterᵢ."],
            ["block_index", "private", "Biến điều khiển iteration."],
            ["offset, bytes_in_block", "private", "Tính riêng cho từng khối."],
            ["counter, keystream", "private", "State cục bộ từng iteration."],
            ["byte_index, AES state", "private", "Biến cục bộ lời gọi."],
        ],
        8.8,
    )
    w.callout("`default(none)` buộc mã nguồn khai báo rõ dữ liệu shared; biến khai báo trong thân iteration tự có phạm vi riêng.", 0xE8F3EC, 11.5)


def page_7(w: Writer):
    w.title("6. VÌ SAO KHÔNG CÓ RACE CONDITION?")
    w.image(VISUAL / "race_free_output.png", 14.8, "Hình 7. Mỗi khối ghi đúng vùng output của chính nó")
    w.callout("Khối i ghi [16i … min(16i+15, N−1)]\nKhối j ghi [16j … min(16j+15, N−1)] — với i ≠ j, hai vùng không giao nhau.", 0xE8F3EC, 12)
    w.table(
        "Bảng 6. Kiểm tra phụ thuộc giữa hai iteration i và j",
        [
            ["Phụ thuộc", "Kết quả", "Giải thích"],
            ["RAW", "Không", "Không iteration nào đọc output của iteration khác."],
            ["WAR", "Không", "Không ghi đè dữ liệu mà iteration khác cần đọc."],
            ["WAW", "Không", "Các khoảng output tách biệt."],
            ["Loop-carried", "Không", "Counterᵢ được suy ra trực tiếp từ i."],
        ],
        9.3,
    )
    w.paragraph(
        "Nếu dùng `shared_counter++`, nhiều luồng sẽ cùng sửa một counter và có thể nhận giá trị trùng hoặc sai thứ tự. "
        "Hiện thực tránh hoàn toàn trạng thái chung có thể thay đổi bằng `Counterᵢ = Counter₀ + block_index`.",
        indent=0,
    )
    w.callout("Không cần mutex, atomic, critical hay lock.", 0xFFF1D6, 13)


def page_8(w: Writer):
    w.title("7. ẢNH RGB ĐƯỢC ĐỔI THÀNH KHỐI AES NHƯ THẾ NÀO?")
    w.image(VISUAL / "rgb_openmp_pipeline.png", 14.5, "Hình 8. Từ pixel RGB đến các nhóm block_index được OpenMP phân phối")
    w.paragraph(
        "Một pixel RGB có 3 byte R–G–B, còn AES xử lý đúng 16 byte. Vì 16 không chia hết cho 3, một khối AES có thể chứa byte của nhiều pixel và kết thúc giữa một pixel. "
        "Điều này đúng vì AES xử lý luồng byte, không hiểu ngữ nghĩa pixel.",
        indent=0,
    )
    w.table(
        "Bảng 7. Dữ liệu thật của ảnh demo",
        [
            ["Ảnh nguồn", "Kích thước", "Pixel", "RGB byte", "Khối AES"],
            ["data/input/test.png", "1086 × 1448 × 3", "1.572.528", "4.717.584", "294.849"],
        ],
        9.3,
    )
    w.callout("Ảnh KHÔNG được chia theo hàng, pixel hoặc kênh màu.\nĐơn vị chia việc vẫn là một khối AES-CTR 16 byte.", 0xFDE9E7, 12)


def page_9(w: Writer):
    w.title("8. DEMO ẢNH RGB: MÃ HÓA, GIẢI MÃ VÀ XÁC MINH")
    w.image(REPORT_ASSETS / "rgb_demo_comparison_report.png", 15.2, "Hình 9. Ảnh gốc → trực quan hóa ciphertext → ảnh khôi phục")
    w.paragraph(
        "Ảnh giữa được tạo bằng cách diễn giải trực tiếp các byte ciphertext AES-CTR thành giá trị RGB. Đây không phải container PNG được mã hóa; vẻ ngoài giống nhiễu cũng không tự nó chứng minh độ an toàn mật mã.",
        indent=0,
    )
    w.table(
        "Bảng 8. Kết quả đúng đắn của demo",
        [
            ["Kiểm tra", "Kết quả"],
            ["V0 so với V1: 1 / 2 / 4 / 8 / 16 luồng", "PASS ở mọi cấu hình"],
            ["Byte RGB sai / pixel sai", "0 / 0"],
            ["MSE / PSNR", "0 / infinity"],
            ["SHA-256 original = recovered", "61ec1850…d909bcee — MATCH"],
            ["SHA-256 ciphertext", "3fd016dd…0577694 — DIFFERENT"],
        ],
        9.5,
    )
    w.callout("Mã hóa và giải mã CTR là cùng phép XOR với cùng dòng khóa.\nKhôi phục byte-for-byte xác nhận pipeline đúng.", 0xE8F3EC, 12.5)
    w.paragraph(
        "Lưu ý: khóa và counter cố định chỉ phục vụ tái lập học thuật; hệ thống thực không được tái sử dụng cùng chuỗi key/counter cho các plaintext độc lập.",
        italic=True,
        indent=0,
        size=11.5,
    )


def page_10(w: Writer):
    w.title("9. HIỆU NĂNG ĐO ĐƯỢC VÀ KẾT LUẬN")
    w.image(ROOT / "results" / "figures" / "speedup_vs_threads.png", 9.4, "Hình 10. Độ tăng tốc theo số luồng trên Intel Core i5-13400F")
    w.table(
        "Bảng 9. Thời gian trung bình chính thức (ms, 10 lượt đo/cấu hình)",
        [
            ["Dung lượng", "V0", "OMP 2", "OMP 4", "OMP 8", "OMP 16"],
            ["1 MiB", "10,135", "5,327", "2,849", "2,891", "3,373"],
            ["4 MiB", "40,702", "21,371", "13,170", "10,692", "7,397"],
            ["16 MiB", "162,452", "85,041", "46,601", "41,246", "28,599"],
            ["64 MiB", "653,163", "341,246", "178,367", "143,910", "107,946"],
            ["256 MiB", "2.597,531", "1.363,228", "687,377", "538,413", "379,237"],
        ],
        8.6,
    )
    w.callout("1 MiB: OMP 4 = 2,849 ms; tăng lên 8/16 luồng không nhanh hơn vì overhead.\n256 MiB: OMP 16 = 379,237 ms; speedup = 6,849× vì có đủ công việc để bù chi phí OpenMP.", 0xD9EAF7, 11.5)
    w.paragraph(
        "Kết luận: tính hữu ích của AES-CTR song song phụ thuộc mạnh vào kích thước workload. Dữ liệu nhỏ có thể đã đủ nhanh ở tuần tự và quá nhiều luồng gây hại; dữ liệu lớn, batch hoặc stream hưởng lợi rõ rệt từ song song hóa theo khối.",
        indent=0,
        size=12.0,
    )
    w.callout("Thông điệp cuối: không tăng tốc một khối AES; tăng tốc bằng cách xử lý nhiều khối AES-CTR độc lập cùng lúc.", 0xFFF1D6, 12.5)
    w.paragraph(
        "Nguồn: NIST FIPS 197-upd1; NIST SP 800-38A; OpenMP 4.5; artifacts của dự án.",
        align=CENTER,
        italic=True,
        size=9.5,
        indent=0,
        bottom=0,
    )


def build_document(desktop):
    doc = desktop.loadComponentFromURL("private:factory/swriter", "_blank", 0, ())
    styles = configure_styles(doc)
    configure_header_footer(doc, styles)
    w = Writer(doc, styles)
    pages = (page_1, page_2, page_3, page_4, page_5, page_6, page_7, page_8, page_9, page_10)
    for index, page in enumerate(pages):
        if index:
            w.page_break()
        page(w)
    for path in (DOCX_OUTPUT, PDF_OUTPUT):
        if path.exists():
            path.unlink()
    doc.storeAsURL(
        uno.systemPathToFileUrl(str(DOCX_OUTPUT.resolve())),
        (property_value("FilterName", "Office Open XML Text"),),
    )
    doc.storeToURL(
        uno.systemPathToFileUrl(str(PDF_OUTPUT.resolve())),
        (property_value("FilterName", "writer_pdf_Export"), property_value("Overwrite", True)),
    )
    doc.close(True)


def start_office():
    profile = Path(tempfile.mkdtemp(prefix="ltss2-visual-lo-"))
    port = 22000 + os.getpid() % 1000
    accept = f"socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext"
    process = subprocess.Popen(
        [
            "libreoffice",
            "--headless",
            "--nologo",
            "--nodefault",
            "--norestore",
            "--nofirststartwizard",
            f"-env:UserInstallation={uno.systemPathToFileUrl(str(profile))}",
            f"--accept={accept}",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    local = uno.getComponentContext()
    resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
    context = None
    for _ in range(80):
        if process.poll() is not None:
            raise RuntimeError("LibreOffice stopped before UNO connection")
        try:
            context = resolver.resolve(f"uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext")
            break
        except Exception:
            time.sleep(0.25)
    if context is None:
        process.terminate()
        raise RuntimeError("Cannot connect to LibreOffice")
    desktop = context.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", context)
    return process, profile, desktop


def pdf_pages(path: Path) -> int:
    output = subprocess.check_output(["pdfinfo", str(path)], text=True)
    match = re.search(r"^Pages:\s+(\d+)$", output, re.MULTILINE)
    if not match:
        raise RuntimeError("Cannot read PDF page count")
    return int(match.group(1))


def main() -> int:
    process, profile, desktop = start_office()
    try:
        build_document(desktop)
    finally:
        try:
            desktop.terminate()
        except Exception:
            pass
        process.wait(timeout=15)
        shutil.rmtree(profile, ignore_errors=True)
    print(f"DOCX: {DOCX_OUTPUT}")
    print(f"PDF: {PDF_OUTPUT}")
    print(f"Pages: {pdf_pages(PDF_OUTPUT)}")
    print(f"Figures: {FIGURE_COUNT}")
    print(f"Tables: {TABLE_COUNT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
