#!/usr/bin/env python3
"""Local web server for the AES-CTR speed demo (standard library only).

The browser cannot run OpenMP, so every measurement is made by the C++
executable build/aes_web_bench; this server only starts it and relays its output.
"""
import argparse
import csv
import json
import os
import platform
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "web" / "static"
BENCH = ROOT / "build" / "aes_web_bench"
SUMMARY = ROOT / "benchmarks" / "summary" / "aes_benchmark_summary.csv"
METADATA = ROOT / "benchmarks" / "raw" / "benchmark_metadata.json"
MAX_BYTES = 256 * 1024 * 1024
MAX_THREADS = 64

FILES = {
    "/": (STATIC / "index.html", "text/html; charset=utf-8"),
    "/app.js": (STATIC / "app.js", "text/javascript; charset=utf-8"),
    "/style.css": (STATIC / "style.css", "text/css; charset=utf-8"),
    "/sample.png": (ROOT / "results" / "demo" / "original_rgb.png", "image/png"),
}

# Two benchmarks at once would distort each other's timings.
run_lock = threading.Lock()
work_dir = None  # set in main()


def cpu_model():
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def physical_cores():
    cores = set()
    for cpu in Path("/sys/devices/system/cpu").glob("cpu[0-9]*/topology/thread_siblings_list"):
        cores.add(cpu.read_text().strip())
    return len(cores) or None


def recorded_results():
    with SUMMARY.open() as handle:
        rows = [
            {
                "mib": int(row["data_size_mib"]),
                "threads": int(row["threads_requested"]),
                "actual": int(row["threads_actual"]),
                "time": float(row["mean_time_ms"]),
                "min": float(row["min_time_ms"]),
                "max": float(row["max_time_ms"]),
                "throughput": float(row["mean_throughput_mib_s"]),
            }
            for row in csv.DictReader(handle)
        ]
    return {"cpu": json.loads(METADATA.read_text())["cpu_model"], "rows": rows}


def bounded_int(query, name, default, low, high):
    value = int(query.get(name, [default])[0])
    if not low <= value <= high:
        raise ValueError(f"{name} phải nằm trong khoảng {low}–{high}")
    return value


class Handler(BaseHTTPRequestHandler):
    def send_bytes(self, body, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, value, status=200):
        self.send_bytes(json.dumps(value).encode(), "application/json", status)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path in FILES:
            file, content_type = FILES[path]
            self.send_bytes(file.read_bytes(), content_type)
        elif path == "/api/info":
            self.send_json({
                "cpu": cpu_model(),
                "logical": os.cpu_count(),
                "physical": physical_cores(),
                "recorded": recorded_results(),
            })
        elif path in ("/api/cipher", "/api/recovered"):
            file = work_dir / path.rsplit("/", 1)[1]
            if file.exists():
                self.send_bytes(file.read_bytes(), "application/octet-stream")
            else:
                self.send_json({"error": "Chưa có kết quả"}, 404)
        else:
            self.send_json({"error": "Không tìm thấy"}, 404)

    def do_POST(self):
        url = urlsplit(self.path)
        # This content type makes other websites' requests need CORS approval,
        # which is never given, so they cannot start benchmarks here.
        if url.path != "/api/run" or self.headers.get("Content-Type") != "application/octet-stream":
            self.send_json({"error": "Yêu cầu không hợp lệ"}, 400)
            return
        try:
            query = parse_qs(url.query)
            length = int(self.headers.get("Content-Length", 0))
            threads = sorted({int(item) for item in query["threads"][0].split(",")})
            if not 1 <= threads[0] <= threads[-1] <= MAX_THREADS:
                raise ValueError(f"Số luồng phải nằm trong khoảng 1–{MAX_THREADS}")
            runs = bounded_int(query, "runs", 5, 1, 20)
            if not 0 <= length <= MAX_BYTES:
                raise ValueError("Dữ liệu quá lớn (tối đa 256 MiB)")
            size = 0 if length else bounded_int(query, "size", 0, 1, MAX_BYTES)
        except (KeyError, ValueError) as error:
            self.send_json({"error": str(error)}, 400)
            return
        if not run_lock.acquire(blocking=False):
            self.send_json({"error": "Một phép đo khác đang chạy, hãy đợi nó xong."}, 409)
            return
        try:
            self.run_benchmark(length, size, threads, runs)
        except (BrokenPipeError, ConnectionResetError):
            pass  # the page was closed; the child has already been stopped
        finally:
            run_lock.release()

    def run_benchmark(self, length, size, threads, runs):
        for name in ("cipher", "recovered"):
            (work_dir / name).unlink(missing_ok=True)
        command = [str(BENCH), "--threads", ",".join(map(str, threads)), "--runs", str(runs)]
        if length:
            source = work_dir / "input"
            with source.open("wb") as handle:
                remaining = length
                while remaining:
                    chunk = self.rfile.read(min(remaining, 1 << 20))
                    if not chunk:
                        raise ConnectionResetError
                    handle.write(chunk)
                    remaining -= len(chunk)
            command += ["--input", str(source),
                        "--cipher-output", str(work_dir / "cipher"),
                        "--recovered-output", str(work_dir / "recovered")]
        else:
            command += ["--size", str(size)]

        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        with tempfile.TemporaryFile() as errors:
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=errors)
            try:
                for line in process.stdout:
                    self.wfile.write(line)
                    self.wfile.flush()
            finally:
                if process.poll() is None:
                    try:
                        process.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                process.stdout.close()
            if process.returncode != 0:
                errors.seek(0)
                message = errors.read().decode(errors="replace").strip()
                message = message or f"Chương trình đo dừng với mã {process.returncode}"
                self.wfile.write(json.dumps({"event": "error", "message": message}).encode() + b"\n")

    def log_message(self, format, *args):
        pass


def main():
    global work_dir
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    options = parser.parse_args()
    if not BENCH.exists():
        parser.error(f"thiếu {BENCH}; hãy chạy ./web/run.sh để build trước")
    with tempfile.TemporaryDirectory(prefix="aes-web-") as directory:
        work_dir = Path(directory)
        server = ThreadingHTTPServer((options.host, options.port), Handler)
        server.daemon_threads = True
        print(f"Mở trình duyệt tại http://{options.host}:{options.port}  (Ctrl+C để dừng)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
