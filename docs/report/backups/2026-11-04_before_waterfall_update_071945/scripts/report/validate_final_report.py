#!/usr/bin/env python3
"""Read-only checks for the final report refactor; never runs a benchmark."""
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "docs/report"
BACKUP = REPORT / "backups/2026-10-06_before_refactor"
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


def tables(source):
    result = {}
    for match in re.finditer(r"^TABLECAP: ((?:Bảng) \d+\.\d+\. (.+))\n((?:\|[^\n]+\n)+)", source, re.M):
        rows = []
        for line in match[3].splitlines():
            cells = [s.strip() for s in line.strip("|").split("|")]
            if not all(re.fullmatch(r":?-{3,}:?", s) for s in cells):
                rows.append(cells)
        result[match[2]] = rows
    return result


def local_number(value, digits=3):
    return f"{value:,.{digits}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def main():
    checks = {}
    manifest = json.loads((BACKUP / "protected_artifacts.json").read_text())
    changed = [name for name, digest in manifest.items()
               if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    assert not changed, changed
    checks["protected_artifacts"] = {"count": len(manifest), "changed": changed}

    source = (REPORT / "final_report_content.md").read_text()
    new_tables = tables(source)
    assert len(new_tables) == 4

    with (ROOT / "benchmarks/raw/aes_benchmark_raw.csv").open() as f:
        raw = list(csv.DictReader(f))
    with (ROOT / "benchmarks/summary/aes_benchmark_summary.csv").open() as f:
        summary = list(csv.DictReader(f))
    groups = defaultdict(list)
    for row in raw:
        groups[(row["implementation"], row["data_size_mib"], row["threads_actual"])].append(row)
    assert len(raw) == 300 and len(groups) == 30 and len(summary) == 30
    assert all(len(rows) == 10 and {int(r["run"]) for r in rows} == set(range(1, 11))
               for rows in groups.values())
    seq = {r["data_size_mib"]: float(r["mean_time_ms"]) for r in summary if r["implementation"] == "sequential"}
    maximum_error = 0.0
    for row in summary:
        samples = groups[(row["implementation"], row["data_size_mib"], row["threads_actual"])]
        times = [float(s["time_ms"]) for s in samples]
        throughputs = [float(s["throughput_mib_s"]) for s in samples]
        speedup = 1.0 if row["implementation"] == "sequential" else seq[row["data_size_mib"]] / statistics.mean(times)
        efficiency = 1.0 if row["implementation"] == "sequential" else speedup / int(row["threads_actual"])
        calculated = {
            "mean_time_ms": statistics.mean(times), "median_time_ms": statistics.median(times),
            "stddev_time_ms": statistics.stdev(times), "min_time_ms": min(times), "max_time_ms": max(times),
            "mean_throughput_mib_s": statistics.mean(throughputs),
            "median_throughput_mib_s": statistics.median(throughputs),
            "speedup_vs_seq": speedup, "parallel_efficiency": efficiency,
        }
        for field, value in calculated.items():
            difference = abs(value - float(row[field]))
            maximum_error = max(maximum_error, difference)
            assert difference < 1e-8, (row, field, difference)
    checks["raw_summary_validation"] = {"samples": 300, "configurations": 30,
                                         "maximum_absolute_error": maximum_error}

    lookup = {(r["data_size_mib"], r["implementation"], int(r["threads_actual"])): r for r in summary}
    performance = new_tables["Cấu hình OpenMP có mean runtime thấp nhất"]
    cells_checked = 0
    for cells in performance[1:]:
        size = cells[0].split()[0]
        best = min((r for r in summary if r["implementation"] == "openmp"
                    and r["data_size_mib"] == size), key=lambda r: float(r["mean_time_ms"]))
        expected = [local_number(seq[size]),
                    f'{best["threads_actual"]}T: {local_number(float(best["mean_time_ms"]))}',
                    local_number(float(best["speedup_vs_seq"])) + "×"]
        assert cells[1:] == expected, (size, cells, expected)
        cells_checked += 3
    checks["benchmark_cells_checked"] = cells_checked
    # Check the reported overhead, efficiency, throughput and variance claims.
    claims = []
    for size in ("1", "4", "16", "64", "256"):
        one = lookup[(size, "openmp", 1)]
        claims.append(local_number(100 * (float(one["mean_time_ms"]) / seq[size] - 1)) + "%")
    for p in (2, 4, 8, 16):
        claims.append(local_number(100 * float(lookup[("256", "openmp", p)]["parallel_efficiency"]), 2) + "%")
    claims += [local_number(max(float(r["mean_throughput_mib_s"]) for r in summary)),
               local_number(max(float(r["throughput_mib_s"]) for r in raw))]
    cvs = [100 * float(r["stddev_time_ms"]) / float(r["mean_time_ms"]) for r in summary]
    claims += [local_number(min(cvs), 6) + "%", local_number(max(cvs), 6) + "%"]
    for claim in claims:
        assert claim in source, claim
    checks["discussion_metrics_checked"] = len(claims)

    originals = Image.open(ROOT / "data/input/test.png").convert("RGB")
    recovered = Image.open(ROOT / "results/demo/recovered_rgb.png").convert("RGB")
    ciphertext = Image.open(ROOT / "results/demo/encrypted_rgb.png").convert("RGB")
    assert originals.size == (1086, 1448) and originals.tobytes() == recovered.tobytes()
    assert originals.tobytes() != ciphertext.tobytes()
    assert len(originals.tobytes()) == 4717584 and math.ceil(4717584 / 16) == 294849
    checks["rgb"] = {"dimensions": [1086, 1448], "pixels": 1572528, "bytes": 4717584,
                     "blocks": 294849, "recovery": "PASS", "mismatched_bytes": 0,
                     "mismatched_pixels": 0, "mse": 0, "psnr": "infinity",
                     "original_sha256": hashlib.sha256(originals.tobytes()).hexdigest()}

    with zipfile.ZipFile(ROOT / "FINAL_REPORT.docx") as archive:
        assert archive.testzip() is None
        document = ET.fromstring(archive.read("word/document.xml"))
        docx_text = " ".join(e.text or "" for e in document.findall(".//w:t", NS))
        fields = [e.text or "" for e in document.findall(".//w:instrText", NS)]
        assert any("TOC" in s for s in fields), fields
        source_rows = list(new_tables.values())
        docx_tables = []
        for table in document.findall(".//w:body/w:tbl", NS):
            docx_tables.append([["".join(e.text or "" for e in cell.findall(".//w:t", NS))
                                 for cell in row.findall("w:tc", NS)] for row in table.findall("w:tr", NS)])
        assert docx_tables == source_rows, "DOCX numeric/table export differs from source"
        body_items = list(document.find("w:body", NS))
        for i, item in enumerate(body_items):
            if item.tag == "{" + NS["w"] + "}tbl":
                preceding = "".join(e.text or "" for e in body_items[i - 1].findall(".//w:t", NS))
                assert preceding.startswith("Bảng "), preceding
            text = "".join(e.text or "" for e in item.findall(".//w:t", NS))
            if re.match(r"^Hình \d+\.\d+\. ", text):
                assert body_items[i - 1].find(".//w:drawing", NS) is not None, text
        checks["caption_placement"] = {"tables": "above", "figures": "below"}
        headings = []
        for para in document.findall(".//w:body/w:p", NS):
            text = "".join(e.text or "" for e in para.findall(".//w:t", NS))
            if text.startswith("CHƯƠNG "):
                headings.append(text)
        assert len(headings) == 5 and all(h.startswith(f"CHƯƠNG {i}.") for i, h in enumerate(headings, 1))
        checks["docx"] = {"chapters": headings, "tables": len(docx_tables), "automatic_toc": True}
        assert "**" not in docx_text
        headers = [n for n in archive.namelist() if re.fullmatch(r"word/header\d+\.xml", n)]
        assert not headers, headers
        footers = [n for n in archive.namelist() if re.fullmatch(r"word/footer\d+\.xml", n)]
        assert footers
        for name in footers:
            footer = ET.fromstring(archive.read(name))
            assert any("PAGE" in (e.text or "") for e in footer.findall(".//w:instrText", NS))
            assert all((e.text or "").strip().isdigit() or not (e.text or "").strip()
                       for e in footer.findall(".//w:t", NS))
        checks["header_footer"] = {"header": "none", "footer": "page number only"}
        styles = ET.fromstring(archive.read("word/styles.xml"))
        for ident, half_points, weight in (("Normal", "26", False), ("Heading1", "32", True),
                                            ("Heading2", "28", True), ("Heading3", "26", True)):
            style = styles.find(f"w:style[@w:styleId='{ident}']", NS)
            assert style is not None, ident
            props = style.find("w:rPr", NS)
            assert props.find("w:rFonts", NS).get("{" + NS["w"] + "}ascii") == "Times New Roman"
            assert props.find("w:sz", NS).get("{" + NS["w"] + "}val") == half_points
            if weight:
                bold = props.find("w:b", NS)
                assert bold is not None and bold.get("{" + NS["w"] + "}val", "true") not in ("0", "false")
        for page_size in document.findall(".//w:pgSz", NS):
            assert abs(int(page_size.get("{" + NS["w"] + "}w")) - 11906) < 5
            assert abs(int(page_size.get("{" + NS["w"] + "}h")) - 16838) < 5
        checks["format"] = {"page": "A4", "font": "Times New Roman", "body_pt": 13,
                             "headings_pt": [16, 14, 13], "heading_bold": True}
        toc_entries = []
        for para in document.findall(".//w:sdt/w:sdtContent/w:p", NS):
            values = [e.text or "" for e in para.findall(".//w:t", NS)]
            if values and values[-1].isdigit():
                toc_entries.append(("".join(values[:-1]), int(values[-1])))

    pdf_text = subprocess.check_output(["pdftotext", "-layout", str(ROOT / "FINAL_REPORT.pdf"), "-"], text=True)
    checks["incorrect_cpu_references"] = {"source": len(re.findall(r"i7|1360P", source, re.I)),
                                           "docx": len(re.findall(r"i7|1360P", docx_text, re.I)),
                                           "pdf": len(re.findall(r"i7|1360P", pdf_text, re.I))}
    assert all(n == 0 for n in checks["incorrect_cpu_references"].values())
    assert "i5-13400F" in docx_text and "i5-13400F" in pdf_text
    assert not re.search(r"Chương [678]|CHƯƠNG [678]", pdf_text)
    figure_defs = re.findall(r"^!\[(Hình \d+\.\d+)\. (.+)\]\((.+)\)\{width=[^}]+\}", source, re.M)
    table_defs = re.findall(r"^TABLECAP: (Bảng \d+\.\d+)\. (.+)", source, re.M)
    defined = {r[0] for r in figure_defs + table_defs}
    mentioned = set(re.findall(r"(?:Hình|Bảng) \d+\.\d+\b", source))
    assert mentioned <= defined, mentioned - defined
    assert len(figure_defs) == 6
    for _, _, path in figure_defs:
        assert (ROOT / path).is_file(), path
    plots = {path for _, _, path in figure_defs if path.startswith("results/figures/")}
    assert len(plots) == 4
    pages = pdf_text.split("\f")[:-1]
    pdf_info = subprocess.check_output(["pdfinfo", str(ROOT / "FINAL_REPORT.pdf")], text=True)
    assert len(pages) == int(re.search(r"^Pages:\s+(\d+)", pdf_info, re.M)[1])
    for page_number, page in enumerate(pages, 1):
        body = [line.strip() for line in page.splitlines()
                if line.strip() and "BÁO CÁO CUỐI KỲ —" not in line and not line.strip().isdigit()]
        assert body, f"Blank PDF page {page_number}"
    normalized = [" ".join(p.split()) for p in pages]
    assert len(toc_entries) == 27, toc_entries
    for title, page_number in toc_entries:
        assert title in normalized[page_number - 1], (title, page_number)
    checks["toc_entries_checked"] = len(toc_entries)
    for kind, title in [item[:2] for item in figure_defs] + table_defs:
        caption = f"{kind}. {title}"
        locations = [i + 1 for i, p in enumerate(normalized) if caption in p]
        assert len(locations) == 1, (caption, locations)
    checks["references"] = {"figures": 6, "numbered_tables": 4, "missing": 0, "caption_occurrences": "PASS"}
    assert len(pages) <= 30, len(pages)
    for number, page in enumerate(pages, 1):
        if number > 1:
            assert page.strip().splitlines()[-1].strip() == str(number), number
    for term in ("parallel num_threads", "default(none)", "omp single", "omp_get_num_threads()",
                 "omp for schedule(static)", "RAW", "WAR", "WAW", "Loop-carried dependency"):
        assert term in source, term
    assert len(re.findall(r"^\[\d+\] ", source, re.M)) == 6
    fonts = subprocess.check_output(["pdffonts", str(ROOT / "FINAL_REPORT.pdf")], text=True)
    assert re.search(r"TimesNewRomanPSMT.*yes\s+yes", fonts)
    assert re.search(r"TimesNewRomanPS-BoldMT.*yes\s+yes", fonts)
    checks["pdf_font_embedding"] = "Times New Roman regular/bold embedded"
    assert "BÁO CÁO CUỐI KỲ —" not in pdf_text
    with tempfile.TemporaryDirectory(prefix="ltss-final-bbox-") as temp:
        bbox_path = Path(temp) / "bbox.html"
        subprocess.run(["pdftotext", "-bbox-layout", str(ROOT / "FINAL_REPORT.pdf"), str(bbox_path)], check=True)
        bbox = ET.parse(bbox_path).getroot()
        words = bbox.findall(".//{http://www.w3.org/1999/xhtml}word")
        overflow = [w.text for w in words if float(w.get("xMin")) < 95 or float(w.get("xMax")) > 541]
        assert not overflow, overflow
    checks["horizontal_text_overflow"] = 0
    checks["pages"] = len(pages)
    checks["status"] = "PASS"
    (REPORT / "report_validation.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(checks, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
