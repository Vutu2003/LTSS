#!/usr/bin/env python3
"""Read-only checks for the editorial revision; never runs a benchmark."""
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import xml.etree.ElementTree as ET
import zipfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "docs/report"
BACKUP = REPORT / "backups/2026-10-05_before_revision"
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
    manifest = json.loads((BACKUP / "artifact_sha256_before.json").read_text())
    changed = [name for name, digest in manifest.items()
               if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    assert not changed, changed
    checks["protected_artifacts"] = {"count": len(manifest), "changed": changed}

    source = (REPORT / "final_report_content.md").read_text()
    original = (BACKUP / "docs/report/final_report_content.md").read_text()
    new_tables, old_tables = tables(source), tables(original)
    preserved = [name for name in old_tables if name not in {
        "Phân chia module trong kho mã", "Môi trường thực nghiệm"}]
    for name in preserved:
        assert new_tables[name] == old_tables[name], name
    checks["unchanged_content_tables"] = len(preserved)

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
    metric_tables = {
        "Thời gian mã hóa trung bình (ms)": ("mean_time_ms", True),
        "Độ tăng tốc so với V0 tuần tự": ("speedup_vs_seq", False),
        "Hiệu suất song song": ("parallel_efficiency", False),
        "Thông lượng trung bình (MiB/s)": ("mean_throughput_mib_s", True),
    }
    cells_checked = 0
    for title, (field, include_seq) in metric_tables.items():
        for cells in new_tables[title][1:]:
            size = cells[0].split()[0]
            configs = [("sequential", 0)] if include_seq else []
            configs += [("openmp", p) for p in (1, 2, 4, 8, 16)]
            expected = []
            for impl, threads in configs:
                value = float(lookup[(size, impl, threads)][field])
                expected.append(local_number(100 * value, 2) + "%" if field == "parallel_efficiency" else local_number(value))
            assert cells[1:] == expected, (title, size, cells[1:], expected)
            cells_checked += len(expected)
    for cells in new_tables["Chi phí OpenMP một luồng so với V0"][1:]:
        size = cells[0].split()[0]
        omp = float(lookup[(size, "openmp", 1)]["mean_time_ms"])
        assert cells[1:] == [local_number(seq[size]), local_number(omp), local_number(100 * (omp / seq[size] - 1)) + "%"]
        cells_checked += 3
    for cells in new_tables["Một số cực trị độ biến thiên thời gian"][1:]:
        match = re.fullmatch(r"(OMP|V0) (\d+) MiB(?: / (\d+) luồng)?", cells[0])
        impl, size, threads = match.groups()
        row = lookup[(size, "openmp" if impl == "OMP" else "sequential", int(threads or 0))]
        mean, sd = float(row["mean_time_ms"]), float(row["stddev_time_ms"])
        assert cells[1:] == [local_number(mean), local_number(sd), local_number(100 * sd / mean) + "%"]
        cells_checked += 3
    checks["benchmark_cells_checked"] = cells_checked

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

    with zipfile.ZipFile(ROOT / "Final_Report_AES_OpenMP.docx") as archive:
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
        assert docx_tables[2:] == source_rows, "DOCX numeric/table export differs from source"
        headings = []
        for para in document.findall(".//w:body/w:p", NS):
            text = "".join(e.text or "" for e in para.findall(".//w:t", NS))
            if text.startswith("CHƯƠNG "):
                headings.append(text)
        assert len(headings) == 5 and all(h.startswith(f"CHƯƠNG {i}.") for i, h in enumerate(headings, 1))
        checks["docx"] = {"chapters": headings, "tables": len(docx_tables), "automatic_toc": True}
        toc_entries = []
        for para in document.findall(".//w:sdt/w:sdtContent/w:p", NS):
            values = [e.text or "" for e in para.findall(".//w:t", NS)]
            if values and values[-1].isdigit():
                toc_entries.append(("".join(values[:-1]), int(values[-1])))

    pdf_text = subprocess.check_output(["pdftotext", "-layout", str(ROOT / "Final_Report_AES_OpenMP.pdf"), "-"], text=True)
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
    assert len(figure_defs) == 17
    for _, _, path in figure_defs:
        assert (ROOT / path).is_file(), path
    plots = {path for _, _, path in figure_defs if path.startswith("results/figures/")}
    assert len(plots) == 9
    pages = pdf_text.split("\f")[:-1]
    pdf_info = subprocess.check_output(["pdfinfo", str(ROOT / "Final_Report_AES_OpenMP.pdf")], text=True)
    assert len(pages) == int(re.search(r"^Pages:\s+(\d+)", pdf_info, re.M)[1])
    for page_number, page in enumerate(pages, 1):
        body = [line.strip() for line in page.splitlines()
                if line.strip() and "BÁO CÁO CUỐI KỲ —" not in line and not line.strip().isdigit()]
        assert body, f"Blank PDF page {page_number}"
    normalized = [" ".join(p.split()) for p in pages]
    assert len(toc_entries) == 26, toc_entries
    for title, page_number in toc_entries:
        assert title in normalized[page_number - 1], (title, page_number)
    checks["toc_entries_checked"] = len(toc_entries)
    for kind, title in [item[:2] for item in figure_defs] + table_defs:
        caption = f"{kind}. {title}"
        locations = [i + 1 for i, p in enumerate(normalized) if caption in p]
        assert len(locations) == 2, (caption, locations)
        list_page = normalized[locations[0] - 1]
        assert re.search(re.escape(caption) + r"\s+" + str(locations[-1]) + r"\b", list_page), (caption, locations)
    checks["references"] = {"figures": 17, "numbered_tables": 14, "missing": 0, "lists_page_numbers": "PASS"}
    checks["pages"] = len(pages)
    checks["status"] = "PASS"
    (REPORT / "report_validation.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(checks, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
