#!/usr/bin/env python3
"""Validate raw AES benchmark samples and generate configuration summaries."""

from __future__ import annotations

import argparse
import csv
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path


BYTES_PER_MIB = 1024 * 1024
DATA_SIZES_MIB = (1, 4, 16, 64, 256)
THREAD_COUNTS = (1, 2, 4, 8, 16)
REQUIRED_COLUMNS = (
    "implementation",
    "data_size_bytes",
    "data_size_mib",
    "aes_blocks",
    "threads_requested",
    "threads_actual",
    "run",
    "time_ms",
    "throughput_mib_s",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate and summarize AES benchmark raw CSV data."
    )
    parser.add_argument(
        "--raw",
        type=Path,
        default=Path("benchmarks/raw/aes_benchmark_raw.csv"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("benchmarks/summary/aes_benchmark_summary.csv"),
    )
    parser.add_argument(
        "--validation-output",
        type=Path,
        default=Path("benchmarks/summary/dataset_validation.txt"),
    )
    parser.add_argument("--runs", type=int, default=10)
    args = parser.parse_args()
    if args.runs <= 0:
        parser.error("--runs must be positive")
    return args


def expected_configurations() -> set[tuple[str, int, int]]:
    configurations: set[tuple[str, int, int]] = set()
    for size_mib in DATA_SIZES_MIB:
        size_bytes = size_mib * BYTES_PER_MIB
        configurations.add(("sequential", size_bytes, 0))
        for threads in THREAD_COUNTS:
            configurations.add(("openmp", size_bytes, threads))
    return configurations


def load_rows(path: Path) -> tuple[list[dict[str, object]], list[str]]:
    issues: list[str] = []
    rows: list[dict[str, object]] = []
    with path.open(newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None:
            return rows, ["raw CSV has no header"]
        missing_columns = [name for name in REQUIRED_COLUMNS if name not in reader.fieldnames]
        if missing_columns:
            return rows, ["missing columns: " + ", ".join(missing_columns)]

        for line_number, raw in enumerate(reader, start=2):
            try:
                row: dict[str, object] = {
                    "implementation": raw["implementation"],
                    "data_size_bytes": int(raw["data_size_bytes"]),
                    "data_size_mib": int(raw["data_size_mib"]),
                    "aes_blocks": int(raw["aes_blocks"]),
                    "threads_requested": int(raw["threads_requested"]),
                    "threads_actual": int(raw["threads_actual"]),
                    "run": int(raw["run"]),
                    "time_ms": float(raw["time_ms"]),
                    "throughput_mib_s": float(raw["throughput_mib_s"]),
                }
            except (TypeError, ValueError) as error:
                issues.append(f"line {line_number}: invalid field: {error}")
                continue
            rows.append(row)
    return rows, issues


def validate_rows(rows: list[dict[str, object]], measured_runs: int) -> list[str]:
    issues: list[str] = []
    expected = expected_configurations()
    expected_rows = len(expected) * measured_runs
    if len(rows) != expected_rows:
        issues.append(f"row count: expected {expected_rows}, found {len(rows)}")

    seen_samples: set[tuple[str, int, int, int]] = set()
    rows_by_config: dict[tuple[str, int, int], list[dict[str, object]]] = defaultdict(list)
    actual_by_config: dict[tuple[str, int, int], set[int]] = defaultdict(set)

    for row in rows:
        implementation = str(row["implementation"])
        size_bytes = int(row["data_size_bytes"])
        size_mib = int(row["data_size_mib"])
        blocks = int(row["aes_blocks"])
        requested = int(row["threads_requested"])
        actual = int(row["threads_actual"])
        run = int(row["run"])
        time_ms = float(row["time_ms"])
        throughput = float(row["throughput_mib_s"])

        config = (implementation, size_bytes, requested)
        sample = (*config, run)
        if sample in seen_samples:
            issues.append(f"duplicate sample: {sample}")
        seen_samples.add(sample)
        rows_by_config[config].append(row)
        actual_by_config[config].add(actual)

        if config not in expected:
            issues.append(f"unexpected configuration: {config}")
        if size_bytes != size_mib * BYTES_PER_MIB:
            issues.append(f"invalid size relationship in sample {sample}")
        if blocks != (size_bytes + 15) // 16:
            issues.append(f"invalid AES block count in sample {sample}")
        if run < 1 or run > measured_runs:
            issues.append(f"invalid run index in sample {sample}")
        if not math.isfinite(time_ms) or time_ms <= 0.0:
            issues.append(f"invalid time in sample {sample}: {time_ms}")
        if not math.isfinite(throughput) or throughput <= 0.0:
            issues.append(f"invalid throughput in sample {sample}: {throughput}")
        if time_ms > 0.0:
            expected_throughput = size_mib / (time_ms / 1000.0)
            if not math.isclose(throughput, expected_throughput, rel_tol=1e-6):
                issues.append(f"throughput formula mismatch in sample {sample}")

        if implementation == "sequential":
            if requested != 0 or actual != 0:
                issues.append(f"sequential thread convention violated in sample {sample}")
        elif implementation == "openmp":
            if actual <= 0 or actual > requested:
                issues.append(f"invalid actual thread count in sample {sample}: {actual}")
        else:
            issues.append(f"unknown implementation in sample {sample}")

    missing = sorted(expected - set(rows_by_config))
    for config in missing:
        issues.append(f"missing configuration: {config}")

    for config in sorted(expected & set(rows_by_config)):
        config_rows = rows_by_config[config]
        if len(config_rows) != measured_runs:
            issues.append(
                f"configuration {config}: expected {measured_runs} rows, "
                f"found {len(config_rows)}"
            )
        observed_runs = {int(row["run"]) for row in config_rows}
        expected_runs = set(range(1, measured_runs + 1))
        if observed_runs != expected_runs:
            issues.append(
                f"configuration {config}: run indices differ from 1..{measured_runs}"
            )
        if len(actual_by_config[config]) != 1:
            issues.append(
                f"configuration {config}: actual thread count varied: "
                f"{sorted(actual_by_config[config])}"
            )

    return issues


def write_validation(
    path: Path,
    rows: list[dict[str, object]],
    measured_runs: int,
    issues: list[str],
) -> None:
    expected_configs = len(expected_configurations())
    expected_rows = expected_configs * measured_runs
    actual_configs = {
        (
            str(row["implementation"]),
            int(row["data_size_bytes"]),
            int(row["threads_requested"]),
        )
        for row in rows
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as output:
        output.write(f"status={'PASS' if not issues else 'FAIL'}\n")
        output.write(f"expected_rows={expected_rows}\n")
        output.write(f"actual_rows={len(rows)}\n")
        output.write(f"expected_configurations={expected_configs}\n")
        output.write(f"actual_configurations={len(actual_configs)}\n")
        output.write(f"measured_runs_per_configuration={measured_runs}\n")
        output.write(f"missing_or_invalid_issue_count={len(issues)}\n")
        output.write(f"duplicate_runs={sum('duplicate sample' in item for item in issues)}\n")
        output.write(f"invalid_times={sum('invalid time' in item for item in issues)}\n")
        output.write(
            f"invalid_throughput={sum('invalid throughput' in item or 'throughput formula' in item for item in issues)}\n"
        )
        if issues:
            output.write("issues:\n")
            for issue in issues:
                output.write(f"- {issue}\n")


def write_summary(path: Path, rows: list[dict[str, object]]) -> int:
    grouped: dict[tuple[str, int, int, int], list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        key = (
            str(row["implementation"]),
            int(row["data_size_bytes"]),
            int(row["threads_requested"]),
            int(row["threads_actual"]),
        )
        grouped[key].append(row)

    sequential_means: dict[int, float] = {}
    for (implementation, size_bytes, _requested, _actual), group in grouped.items():
        if implementation == "sequential":
            sequential_means[size_bytes] = statistics.mean(
                float(row["time_ms"]) for row in group
            )

    fieldnames = (
        "implementation",
        "data_size_bytes",
        "data_size_mib",
        "aes_blocks",
        "threads_requested",
        "threads_actual",
        "count",
        "mean_time_ms",
        "median_time_ms",
        "stddev_time_ms",
        "min_time_ms",
        "max_time_ms",
        "mean_throughput_mib_s",
        "median_throughput_mib_s",
        "speedup_vs_seq",
        "parallel_efficiency",
    )

    def sort_key(item: tuple[tuple[str, int, int, int], list[dict[str, object]]]) -> tuple[int, int, int]:
        (implementation, size_bytes, requested, _actual), _group = item
        return (size_bytes, 0 if implementation == "sequential" else 1, requested)

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as destination:
        writer = csv.DictWriter(destination, fieldnames=fieldnames)
        writer.writeheader()
        for (implementation, size_bytes, requested, actual), group in sorted(
            grouped.items(), key=sort_key
        ):
            times = [float(row["time_ms"]) for row in group]
            throughputs = [float(row["throughput_mib_s"]) for row in group]
            mean_time = statistics.mean(times)
            speedup = (
                1.0
                if implementation == "sequential"
                else sequential_means[size_bytes] / mean_time
            )
            efficiency = 1.0 if implementation == "sequential" else speedup / actual
            first = group[0]
            writer.writerow(
                {
                    "implementation": implementation,
                    "data_size_bytes": size_bytes,
                    "data_size_mib": int(first["data_size_mib"]),
                    "aes_blocks": int(first["aes_blocks"]),
                    "threads_requested": requested,
                    "threads_actual": actual,
                    "count": len(group),
                    "mean_time_ms": f"{mean_time:.9f}",
                    "median_time_ms": f"{statistics.median(times):.9f}",
                    "stddev_time_ms": f"{statistics.stdev(times) if len(times) > 1 else 0.0:.9f}",
                    "min_time_ms": f"{min(times):.9f}",
                    "max_time_ms": f"{max(times):.9f}",
                    "mean_throughput_mib_s": f"{statistics.mean(throughputs):.9f}",
                    "median_throughput_mib_s": f"{statistics.median(throughputs):.9f}",
                    "speedup_vs_seq": f"{speedup:.9f}",
                    "parallel_efficiency": f"{efficiency:.9f}",
                }
            )
    return len(grouped)


def main() -> int:
    args = parse_args()
    if not args.raw.is_file():
        print(f"Raw CSV does not exist: {args.raw}", file=sys.stderr)
        return 1

    rows, parse_issues = load_rows(args.raw)
    issues = parse_issues + validate_rows(rows, args.runs)
    write_validation(args.validation_output, rows, args.runs, issues)
    if issues:
        print("Dataset validation: FAIL", file=sys.stderr)
        for issue in issues:
            print(f"- {issue}", file=sys.stderr)
        return 1

    configuration_count = write_summary(args.output, rows)
    print("Dataset validation: PASS")
    print(f"Raw rows: {len(rows)}")
    print(f"Summary configurations: {configuration_count}")
    print(f"Summary CSV: {args.output}")
    print(f"Validation report: {args.validation_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
