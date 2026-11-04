"""Verify the new waterfall run against its source and record output hashes."""
from pathlib import Path
import csv
import hashlib
import json
from datetime import datetime
from zoneinfo import ZoneInfo

from PIL import Image

RUN = Path(__file__).resolve().parent
ROOT = RUN.parents[2]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def rgb(path):
    with Image.open(path) as image:
        return image.convert("RGB").tobytes()


def values(path):
    return dict(line.split("=", 1) for line in path.read_text().splitlines() if "=" in line)


provenance = json.loads((RUN / "input_provenance.json").read_text())
source = ROOT / provenance["source_file"]
original = source.read_bytes()
source_rgb = rgb(source)
assert digest(original) == provenance["source_sha256"]
assert digest(source_rgb) == provenance["decoded_rgb_sha256"]
assert source_rgb == rgb(ROOT / provenance["decoded_rgb_png"])
for name in ("waterfall_seq.jpg", "waterfall_omp.jpg"):
    assert (ROOT / "data/decrypted" / name).read_bytes() == original
assert (ROOT / "data/encrypted/waterfall_seq.bin").read_bytes() == (ROOT / "data/encrypted/waterfall_omp.bin").read_bytes()

metrics = values(ROOT / "results/demo/rgb_demo_metrics.txt")
assert metrics["ciphertexts_identical"] == "true"
assert metrics["mismatched_pixels"] == "0"
assert metrics["mismatched_rgb_bytes"] == "0"
assert float(metrics["mse"]) == 0
assert source_rgb == rgb(ROOT / "results/demo/original_rgb.png") == rgb(ROOT / "results/demo/recovered_rgb.png")
cipher_rgb = rgb(ROOT / "results/demo/encrypted_rgb.png")
assert cipher_rgb != source_rgb
for threads in (1, 2, 4, 8, 16):
    folder = RUN / f"threads_{threads}"
    thread_metrics = values(folder / "rgb_demo_metrics.txt")
    assert int(thread_metrics["actual_encryption_threads"]) == threads
    assert int(thread_metrics["actual_decryption_threads"]) == threads
    assert thread_metrics["ciphertexts_identical"] == "true"
    assert cipher_rgb == rgb(folder / "encrypted_rgb.png")
    assert source_rgb == rgb(folder / "recovered_rgb.png")

validation = values(ROOT / "benchmarks/summary/dataset_validation.txt")
analysis = values(ROOT / "results/tables/analysis_verification.txt")
assert validation["status"] == analysis["status"] == "PASS"
with (ROOT / "benchmarks/raw/aes_benchmark_raw.csv").open() as stream:
    raw = list(csv.DictReader(stream))
with (ROOT / "benchmarks/summary/aes_benchmark_summary.csv").open() as stream:
    summary = list(csv.DictReader(stream))
metadata = json.loads((ROOT / "benchmarks/raw/benchmark_metadata.json").read_text())
assert len(raw) == 300 and len(summary) == 30
assert metadata["completed"] is True and metadata["measured_rows"] == 300
assert (ROOT / "benchmarks/raw/aes_benchmark_raw.csv").read_bytes() == (RUN / "aes_benchmark_raw.csv").read_bytes()
assert "Benchmark complete: 300 measured rows" in (RUN / "benchmark_final.log").read_text()
assert "100% tests passed out of 3" in (RUN / "pipeline.log").read_text()
figures = sorted((ROOT / "results/figures").glob("*.png"))
assert len(figures) == 9
for figure in figures:
    with Image.open(figure) as image:
        image.verify()

artifacts = [source, ROOT / "results/demo/rgb_demo_comparison.png",
             ROOT / "results/demo/recovered_rgb.png",
             ROOT / "benchmarks/raw/aes_benchmark_raw.csv",
             ROOT / "benchmarks/summary/aes_benchmark_summary.csv", *figures]
record = {
    "status": "PASS",
    "completed_at": datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat(),
    "source": provenance,
    "ctest": "3/3 PASS; see pipeline.log",
    "jpeg_container_recovery": "byte-identical for sequential and OpenMP",
    "rgb_recovery": "byte-identical to JPEG decoded RGB",
    "threads_verified": [1, 2, 4, 8, 16],
    "mismatched_pixels": 0,
    "mse": 0,
    "benchmark_samples": len(raw),
    "benchmark_configurations": len(summary),
    "performance_figures": len(figures),
    "compiler": metadata["compiler"],
    "standard_benchmark_input": "synthetic deterministic data, independently of waterfall.jpg",
    "benchmark_retry": "Initial sandbox shell terminated with exit 143 at 256 MiB; first retry CSV had overlapping writes from surviving process. Final complete matrix rerun outside sandbox into a separate file, validated before publication.",
    "historical_reports": "Existing FINAL_REPORT.docx/PDF and docs/report were not regenerated and describe the previous dataset.",
    "sha256": {str(path.relative_to(ROOT)): digest(path.read_bytes()) for path in artifacts},
}
(RUN / "verification.json").write_text(json.dumps(record, indent=2) + "\n")
report = f"""# Kết quả chạy lại với waterfall.jpg

Hoàn tất: {record['completed_at']}. Trạng thái: **PASS**.

- Ảnh gốc: `data/input/waterfall.jpg`, 1600 × 900, 1.440.000 pixel.
- PNG RGB trung gian: `data/input/waterfall_rgb.png`; giữ nguyên mọi byte RGB đã giải mã từ JPEG.
- Dữ liệu RGB: 4.320.000 byte, 270.000 khối AES.
- Build Release C++17 bằng {metadata['compiler']}; thư mục `build-waterfall/`.
- Kiểm thử: 3/3 PASS (AES, OpenMP, ảnh RGB).
- Mã hóa/giải mã tệp JPEG: bản tuần tự và OpenMP khôi phục tệp gốc giống từng byte.
- Demo RGB: cả 1/2/4/8/16 luồng đều đạt; ciphertext giống nhau; 0 byte/pixel sai, MSE = 0.
- Demo cuối, 8 luồng: tuần tự {float(metrics['sequential_time_ms']):.3f} ms; mã hóa OpenMP {float(metrics['openmp_encryption_time_ms']):.3f} ms; giải mã OpenMP {float(metrics['openmp_decryption_time_ms']):.3f} ms. Đây là phép đo demo đơn lẻ.
- Benchmark chuẩn: 300 mẫu, 30 cấu hình, 2 warm-up và 10 lần đo/cấu hình; input tổng hợp 1/4/16/64/256 MiB độc lập với ảnh waterfall.
- Summary và phân tích được kiểm chứng; đã tạo lại 9 biểu đồ trong `results/figures/`.

## Tệp kết quả

- `results/demo/rgb_demo_comparison.png`: ảnh gốc / mã hóa / khôi phục.
- `results/demo/recovered_rgb.png`: ảnh RGB khôi phục.
- `results/demo/rgb_demo_summary.md`: chỉ số demo và SHA-256 RGB.
- `data/decrypted/waterfall_seq.jpg`, `data/decrypted/waterfall_omp.jpg`: JPEG khôi phục.
- `benchmarks/raw/aes_benchmark_raw.csv`: 300 mẫu mới.
- `benchmarks/summary/aes_benchmark_summary.csv`: thống kê 30 cấu hình.
- `results/tables/performance_summary.md`: phân tích hiệu năng mới.
- `{RUN.relative_to(ROOT)}/verification.json`: kiểm chứng độc lập và hash đầu ra.
- `{RUN.relative_to(ROOT)}/previous_outputs.tar.gz`: bản sao lưu kết quả trước khi chạy.

## Môi trường và phạm vi

Các công cụ còn thiếu được tải vào `/tmp/ltss2-python-deps` và `/tmp/ltss2-compiler`, không cài hệ thống. Script `{RUN.relative_to(ROOT)}/run_pipeline.sh` ghi lại các bước chạy và cần những công cụ này còn tồn tại.

Lượt chạy trong sandbox bị dừng ở 256 MiB (exit 143), nhưng tiến trình con còn ghi tiếp, làm CSV của lần thử lại bị ghi chồng. Bộ dữ liệu cuối cùng được đo lại đầy đủ ngoài sandbox vào tệp riêng, kiểm chứng đủ 300 mẫu rồi mới sao chép vào `benchmarks/`. `pipeline.log` giữ log lần đầu; `benchmark_final.log`, metadata benchmark và `verification.json` xác nhận lần hoàn tất.

Các báo cáo biên tập sẵn `FINAL_REPORT.docx`, `FINAL_REPORT.pdf` và `docs/report/` vẫn là tài liệu của bộ dữ liệu cũ; chưa được biên tập/xuất lại cho lần chạy này. Báo cáo này mô tả các kết quả mới.
"""
(RUN / "run_summary.md").write_text(report)
(ROOT / "results/reports/waterfall_run_report.md").write_text(report)
print(json.dumps({key: record[key] for key in ("status", "benchmark_samples", "benchmark_configurations", "performance_figures", "mismatched_pixels", "mse")}, indent=2))
