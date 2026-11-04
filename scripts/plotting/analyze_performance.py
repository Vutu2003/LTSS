#!/usr/bin/env python3
"""Verify, analyze, tabulate, and plot the existing AES benchmark dataset."""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import ScalarFormatter


EXPECTED_RAW_ROWS = 300
EXPECTED_CONFIGURATIONS = 30
EXPECTED_RUNS = 10
DATA_SIZES_MIB = (1, 4, 16, 64, 256)
THREAD_COUNTS = (1, 2, 4, 8, 16)

RAW_COLUMNS = (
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

SUMMARY_COLUMNS = (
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

FLOAT_SUMMARY_COLUMNS = (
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

COLORS = ("#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#000000")
MARKERS = ("o", "s", "^", "D", "v", "P")
LINESTYLES = ("-", "--", "-.", ":", (0, (5, 2)), (0, (3, 1, 1, 1)))


@dataclass(frozen=True, order=True)
class ConfigKey:
    implementation: str
    data_size_bytes: int
    data_size_mib: int
    aes_blocks: int
    threads_requested: int
    threads_actual: int


@dataclass(frozen=True)
class RawRow:
    key: ConfigKey
    run: int
    time_ms: float
    throughput_mib_s: float


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analyze the existing validated AES benchmark dataset."
    )
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--validation", type=Path, required=True)
    parser.add_argument("--figures-dir", type=Path, required=True)
    parser.add_argument("--tables-dir", type=Path, required=True)
    return parser.parse_args()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def require_columns(actual: list[str] | None, required: Iterable[str], label: str) -> None:
    if actual is None:
        raise ValueError(f"{label} has no header")
    missing = [column for column in required if column not in actual]
    if missing:
        raise ValueError(f"{label} missing columns: {', '.join(missing)}")


def load_raw(path: Path) -> list[RawRow]:
    rows: list[RawRow] = []
    with path.open(newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        require_columns(reader.fieldnames, RAW_COLUMNS, "raw CSV")
        for line_number, raw in enumerate(reader, start=2):
            try:
                key = ConfigKey(
                    raw["implementation"],
                    int(raw["data_size_bytes"]),
                    int(raw["data_size_mib"]),
                    int(raw["aes_blocks"]),
                    int(raw["threads_requested"]),
                    int(raw["threads_actual"]),
                )
                row = RawRow(
                    key,
                    int(raw["run"]),
                    float(raw["time_ms"]),
                    float(raw["throughput_mib_s"]),
                )
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f"raw CSV line {line_number}: {error}") from error
            rows.append(row)
    return rows


def load_summary(path: Path) -> dict[ConfigKey, dict[str, float | int | str]]:
    rows: dict[ConfigKey, dict[str, float | int | str]] = {}
    with path.open(newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        require_columns(reader.fieldnames, SUMMARY_COLUMNS, "summary CSV")
        for line_number, raw in enumerate(reader, start=2):
            try:
                key = ConfigKey(
                    raw["implementation"],
                    int(raw["data_size_bytes"]),
                    int(raw["data_size_mib"]),
                    int(raw["aes_blocks"]),
                    int(raw["threads_requested"]),
                    int(raw["threads_actual"]),
                )
                converted: dict[str, float | int | str] = dict(raw)
                converted["count"] = int(raw["count"])
                for column in FLOAT_SUMMARY_COLUMNS:
                    converted[column] = float(raw[column])
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f"summary CSV line {line_number}: {error}") from error
            if key in rows:
                raise ValueError(f"duplicate summary configuration: {key}")
            rows[key] = converted
    return rows


def validate_dataset(rows: list[RawRow], validation_path: Path) -> None:
    if len(rows) != EXPECTED_RAW_ROWS:
        raise ValueError(f"expected {EXPECTED_RAW_ROWS} raw rows, found {len(rows)}")
    groups: dict[ConfigKey, list[RawRow]] = defaultdict(list)
    samples: set[tuple[ConfigKey, int]] = set()
    for row in rows:
        if not math.isfinite(row.time_ms) or row.time_ms <= 0.0:
            raise ValueError(f"invalid time: {row}")
        if not math.isfinite(row.throughput_mib_s) or row.throughput_mib_s <= 0.0:
            raise ValueError(f"invalid throughput: {row}")
        sample = (row.key, row.run)
        if sample in samples:
            raise ValueError(f"duplicate raw sample: {sample}")
        samples.add(sample)
        groups[row.key].append(row)

    if len(groups) != EXPECTED_CONFIGURATIONS:
        raise ValueError(
            f"expected {EXPECTED_CONFIGURATIONS} configurations, found {len(groups)}"
        )
    for key, group in groups.items():
        if len(group) != EXPECTED_RUNS:
            raise ValueError(f"configuration {key} has {len(group)} runs")
        if {row.run for row in group} != set(range(1, EXPECTED_RUNS + 1)):
            raise ValueError(f"configuration {key} has invalid run indices")

    validation_text = validation_path.read_text(encoding="utf-8")
    if "status=PASS" not in validation_text:
        raise ValueError("Milestone 4 dataset validation is not PASS")


def recompute_summary(rows: list[RawRow]) -> dict[ConfigKey, dict[str, float | int]]:
    groups: dict[ConfigKey, list[RawRow]] = defaultdict(list)
    for row in rows:
        groups[row.key].append(row)

    recomputed: dict[ConfigKey, dict[str, float | int]] = {}
    for key, group in groups.items():
        times = np.asarray([row.time_ms for row in group], dtype=np.float64)
        throughputs = np.asarray(
            [row.throughput_mib_s for row in group], dtype=np.float64
        )
        recomputed[key] = {
            "count": len(group),
            "mean_time_ms": float(np.mean(times)),
            "median_time_ms": float(np.median(times)),
            "stddev_time_ms": float(np.std(times, ddof=1)),
            "min_time_ms": float(np.min(times)),
            "max_time_ms": float(np.max(times)),
            "mean_throughput_mib_s": float(np.mean(throughputs)),
            "median_throughput_mib_s": float(np.median(throughputs)),
        }

    sequential_means = {
        key.data_size_mib: float(values["mean_time_ms"])
        for key, values in recomputed.items()
        if key.implementation == "sequential"
    }
    for key, values in recomputed.items():
        if key.implementation == "sequential":
            speedup = 1.0
            efficiency = 1.0
        else:
            speedup = sequential_means[key.data_size_mib] / float(values["mean_time_ms"])
            efficiency = speedup / key.threads_actual
        values["speedup_vs_seq"] = speedup
        values["parallel_efficiency"] = efficiency
    return recomputed


def verify_summary(
    recalculated: dict[ConfigKey, dict[str, float | int]],
    supplied: dict[ConfigKey, dict[str, float | int | str]],
) -> tuple[float, float]:
    if set(recalculated) != set(supplied):
        missing = set(recalculated) - set(supplied)
        extra = set(supplied) - set(recalculated)
        raise ValueError(f"summary configuration mismatch; missing={missing}, extra={extra}")

    maximum_absolute_difference = 0.0
    maximum_relative_difference = 0.0
    for key, expected in recalculated.items():
        actual = supplied[key]
        if int(actual["count"]) != int(expected["count"]):
            raise ValueError(f"summary count mismatch for {key}")
        for column in FLOAT_SUMMARY_COLUMNS:
            expected_value = float(expected[column])
            actual_value = float(actual[column])
            absolute_difference = abs(expected_value - actual_value)
            relative_difference = absolute_difference / max(abs(expected_value), 1e-15)
            maximum_absolute_difference = max(
                maximum_absolute_difference, absolute_difference
            )
            maximum_relative_difference = max(
                maximum_relative_difference, relative_difference
            )
            if not math.isclose(
                expected_value, actual_value, rel_tol=1e-7, abs_tol=1e-6
            ):
                raise ValueError(
                    f"summary mismatch for {key}, {column}: "
                    f"expected {expected_value}, found {actual_value}"
                )
    return maximum_absolute_difference, maximum_relative_difference


def find_key(
    metrics: dict[ConfigKey, dict[str, float | int]],
    implementation: str,
    size_mib: int,
    threads: int,
) -> ConfigKey:
    matches = [
        key
        for key in metrics
        if key.implementation == implementation
        and key.data_size_mib == size_mib
        and key.threads_requested == threads
    ]
    if len(matches) != 1:
        raise ValueError(
            f"expected one configuration for {implementation}/{size_mib}/{threads}"
        )
    return matches[0]


def metric(
    metrics: dict[ConfigKey, dict[str, float | int]],
    implementation: str,
    size_mib: int,
    threads: int,
    column: str,
) -> float:
    return float(metrics[find_key(metrics, implementation, size_mib, threads)][column])


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as destination:
        writer = csv.DictWriter(destination, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def generate_tables(
    metrics: dict[ConfigKey, dict[str, float | int]], tables_dir: Path
) -> dict[str, object]:
    tables_dir.mkdir(parents=True, exist_ok=True)

    variability_rows: list[dict[str, object]] = []
    for key in sorted(
        metrics,
        key=lambda item: (
            item.data_size_mib,
            0 if item.implementation == "sequential" else 1,
            item.threads_requested,
        ),
    ):
        mean_time = float(metrics[key]["mean_time_ms"])
        stddev = float(metrics[key]["stddev_time_ms"])
        variability_rows.append(
            {
                "implementation": key.implementation,
                "data_size_mib": key.data_size_mib,
                "threads": key.threads_actual,
                "mean_time_ms": f"{mean_time:.9f}",
                "stddev_time_ms": f"{stddev:.9f}",
                "cv_percent": f"{stddev / mean_time * 100.0:.9f}",
            }
        )
    write_csv(
        tables_dir / "measurement_variability.csv",
        list(variability_rows[0]),
        variability_rows,
    )

    overhead_rows: list[dict[str, object]] = []
    for size in DATA_SIZES_MIB:
        seq_time = metric(metrics, "sequential", size, 0, "mean_time_ms")
        omp1_time = metric(metrics, "openmp", size, 1, "mean_time_ms")
        overhead_rows.append(
            {
                "data_size_mib": size,
                "seq_mean_ms": f"{seq_time:.9f}",
                "omp1_mean_ms": f"{omp1_time:.9f}",
                "overhead_ms": f"{omp1_time - seq_time:.9f}",
                "overhead_percent": f"{(omp1_time - seq_time) / seq_time * 100.0:.9f}",
            }
        )
    write_csv(
        tables_dir / "openmp_1thread_overhead.csv",
        list(overhead_rows[0]),
        overhead_rows,
    )

    scalability_rows: list[dict[str, object]] = []
    for size in DATA_SIZES_MIB:
        row: dict[str, object] = {
            "data_size_mib": size,
            "seq_mean_ms": f"{metric(metrics, 'sequential', size, 0, 'mean_time_ms'):.9f}",
        }
        for threads in THREAD_COUNTS:
            row[f"omp{threads}_mean_ms"] = (
                f"{metric(metrics, 'openmp', size, threads, 'mean_time_ms'):.9f}"
            )
        for threads in THREAD_COUNTS:
            row[f"speedup_{threads}"] = (
                f"{metric(metrics, 'openmp', size, threads, 'speedup_vs_seq'):.9f}"
            )
        for threads in THREAD_COUNTS:
            row[f"efficiency_{threads}"] = (
                f"{metric(metrics, 'openmp', size, threads, 'parallel_efficiency'):.9f}"
            )
        row["seq_throughput"] = (
            f"{metric(metrics, 'sequential', size, 0, 'mean_throughput_mib_s'):.9f}"
        )
        for threads in THREAD_COUNTS:
            row[f"omp{threads}_throughput"] = (
                f"{metric(metrics, 'openmp', size, threads, 'mean_throughput_mib_s'):.9f}"
            )
        scalability_rows.append(row)
    write_csv(
        tables_dir / "scalability_summary.csv",
        list(scalability_rows[0]),
        scalability_rows,
    )

    best_rows: list[dict[str, object]] = []
    for size in DATA_SIZES_MIB:
        candidates = [key for key in metrics if key.data_size_mib == size]
        fastest = min(candidates, key=lambda key: float(metrics[key]["mean_time_ms"]))
        highest_throughput = max(
            candidates, key=lambda key: float(metrics[key]["mean_throughput_mib_s"])
        )
        highest_speedup = max(
            candidates, key=lambda key: float(metrics[key]["speedup_vs_seq"])
        )
        best_rows.append(
            {
                "data_size_mib": size,
                "min_runtime_implementation": fastest.implementation,
                "min_runtime_threads": fastest.threads_actual,
                "min_mean_runtime_ms": f"{float(metrics[fastest]['mean_time_ms']):.9f}",
                "max_throughput_implementation": highest_throughput.implementation,
                "max_throughput_threads": highest_throughput.threads_actual,
                "max_mean_throughput_mib_s": f"{float(metrics[highest_throughput]['mean_throughput_mib_s']):.9f}",
                "max_speedup_implementation": highest_speedup.implementation,
                "max_speedup_threads": highest_speedup.threads_actual,
                "max_speedup_vs_seq": f"{float(metrics[highest_speedup]['speedup_vs_seq']):.9f}",
            }
        )
    write_csv(
        tables_dir / "best_observed_by_size.csv",
        list(best_rows[0]),
        best_rows,
    )

    cv_values = [float(row["cv_percent"]) for row in variability_rows]
    minimum_cv_row = variability_rows[int(np.argmin(cv_values))]
    maximum_cv_row = variability_rows[int(np.argmax(cv_values))]
    return {
        "variability_rows": variability_rows,
        "overhead_rows": overhead_rows,
        "scalability_rows": scalability_rows,
        "best_rows": best_rows,
        "minimum_cv_row": minimum_cv_row,
        "maximum_cv_row": maximum_cv_row,
    }


def configure_plot_style() -> None:
    plt.rcParams.update(
        {
            "figure.figsize": (8.4, 5.4),
            "figure.dpi": 120,
            "savefig.dpi": 300,
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.labelsize": 10,
            "legend.fontsize": 8.5,
            "lines.linewidth": 1.8,
            "lines.markersize": 5.5,
            "axes.grid": True,
            "grid.alpha": 0.28,
            "grid.linestyle": ":",
        }
    )


def save_figure(fig: plt.Figure, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_plots(
    metrics: dict[ConfigKey, dict[str, float | int]],
    table_data: dict[str, object],
    figures_dir: Path,
) -> None:
    figures_dir.mkdir(parents=True, exist_ok=True)
    configure_plot_style()
    threads = np.asarray(THREAD_COUNTS)
    sizes = np.asarray(DATA_SIZES_MIB)

    fig, ax = plt.subplots()
    for index, size in enumerate(DATA_SIZES_MIB):
        means = [metric(metrics, "openmp", size, t, "mean_time_ms") for t in THREAD_COUNTS]
        errors = [metric(metrics, "openmp", size, t, "stddev_time_ms") for t in THREAD_COUNTS]
        color = COLORS[index]
        ax.errorbar(
            threads,
            means,
            yerr=errors,
            marker=MARKERS[index],
            linestyle=LINESTYLES[index],
            color=color,
            capsize=2.5,
            label=f"{size} MiB",
        )
        ax.axhline(
            metric(metrics, "sequential", size, 0, "mean_time_ms"),
            color=color,
            linewidth=0.8,
            linestyle=":",
            alpha=0.45,
        )
    ax.set_xticks(THREAD_COUNTS)
    ax.set_xlabel("OpenMP threads")
    ax.set_ylabel("Mean runtime (ms), error bars ±1 SD")
    ax.set_title("AES-CTR Runtime vs OpenMP Thread Count")
    ax.set_ylim(bottom=0)
    ax.legend(title="Data size")
    save_figure(fig, figures_dir / "runtime_vs_threads.png")

    fig, ax = plt.subplots()
    for index, size in enumerate(DATA_SIZES_MIB):
        values = [metric(metrics, "openmp", size, t, "speedup_vs_seq") for t in THREAD_COUNTS]
        ax.plot(
            threads,
            values,
            marker=MARKERS[index],
            linestyle=LINESTYLES[index],
            color=COLORS[index],
            label=f"{size} MiB",
        )
    ax.plot(threads, threads, color="black", linestyle="--", linewidth=1.2, label="Ideal S(p)=p")
    ax.set_xticks(THREAD_COUNTS)
    ax.set_xlabel("OpenMP threads")
    ax.set_ylabel("Speedup vs dedicated sequential V0")
    ax.set_title("AES-CTR Speedup vs OpenMP Thread Count")
    ax.set_ylim(bottom=0)
    ax.legend(title="Data size")
    save_figure(fig, figures_dir / "speedup_vs_threads.png")

    fig, ax = plt.subplots()
    all_efficiencies: list[float] = []
    for index, size in enumerate(DATA_SIZES_MIB):
        values = [
            metric(metrics, "openmp", size, t, "parallel_efficiency") * 100.0
            for t in THREAD_COUNTS
        ]
        all_efficiencies.extend(values)
        ax.plot(
            threads,
            values,
            marker=MARKERS[index],
            linestyle=LINESTYLES[index],
            color=COLORS[index],
            label=f"{size} MiB",
        )
    ax.axhline(100.0, color="black", linestyle="--", linewidth=1.2, label="100% ideal")
    ax.set_xticks(THREAD_COUNTS)
    ax.set_xlabel("OpenMP threads")
    ax.set_ylabel("Parallel efficiency (%)")
    ax.set_title("AES-CTR Parallel Efficiency vs Thread Count")
    ax.set_ylim(0, max(105.0, max(all_efficiencies) * 1.08))
    ax.legend(title="Data size")
    save_figure(fig, figures_dir / "efficiency_vs_threads.png")

    fig, ax = plt.subplots()
    for index, size in enumerate(DATA_SIZES_MIB):
        values = [
            metric(metrics, "openmp", size, t, "mean_throughput_mib_s")
            for t in THREAD_COUNTS
        ]
        color = COLORS[index]
        ax.plot(
            threads,
            values,
            marker=MARKERS[index],
            linestyle=LINESTYLES[index],
            color=color,
            label=f"{size} MiB",
        )
        ax.axhline(
            metric(metrics, "sequential", size, 0, "mean_throughput_mib_s"),
            color=color,
            linewidth=0.8,
            linestyle=":",
            alpha=0.45,
        )
    ax.set_xticks(THREAD_COUNTS)
    ax.set_xlabel("OpenMP threads")
    ax.set_ylabel("Mean throughput (MiB/s)")
    ax.set_title("AES-CTR Throughput vs OpenMP Thread Count")
    ax.set_ylim(bottom=0)
    ax.legend(title="Data size")
    save_figure(fig, figures_dir / "throughput_vs_threads.png")

    fig, ax = plt.subplots()
    series = [("Sequential", "sequential", 0)] + [
        (f"OpenMP {threads_count}", "openmp", threads_count)
        for threads_count in THREAD_COUNTS
    ]
    for index, (label, implementation, thread_count) in enumerate(series):
        values = [
            metric(metrics, implementation, size, thread_count, "mean_time_ms")
            for size in DATA_SIZES_MIB
        ]
        ax.plot(
            sizes,
            values,
            marker=MARKERS[index],
            linestyle=LINESTYLES[index],
            color=COLORS[index],
            label=label,
        )
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xticks(DATA_SIZES_MIB)
    ax.get_xaxis().set_major_formatter(ScalarFormatter())
    ax.set_xlabel("Data size (MiB, log2 scale)")
    ax.set_ylabel("Mean runtime (ms, log scale)")
    ax.set_title("AES-CTR Runtime vs Data Size")
    ax.legend()
    save_figure(fig, figures_dir / "runtime_vs_data_size.png")

    fig, ax = plt.subplots()
    for index, thread_count in enumerate(THREAD_COUNTS):
        values = [
            metric(metrics, "openmp", size, thread_count, "speedup_vs_seq")
            for size in DATA_SIZES_MIB
        ]
        ax.plot(
            sizes,
            values,
            marker=MARKERS[index],
            linestyle=LINESTYLES[index],
            color=COLORS[index],
            label=f"{thread_count} thread{'s' if thread_count != 1 else ''}",
        )
    ax.set_xscale("log", base=2)
    ax.set_xticks(DATA_SIZES_MIB)
    ax.get_xaxis().set_major_formatter(ScalarFormatter())
    ax.set_xlabel("Data size (MiB, log2 scale)")
    ax.set_ylabel("Speedup vs dedicated sequential V0")
    ax.set_title("AES-CTR Speedup vs Data Size")
    ax.set_ylim(bottom=0)
    ax.legend()
    save_figure(fig, figures_dir / "speedup_vs_data_size.png")

    fig, ax = plt.subplots()
    for index, (label, implementation, thread_count) in enumerate(series):
        values = [
            metric(metrics, implementation, size, thread_count, "mean_throughput_mib_s")
            for size in DATA_SIZES_MIB
        ]
        ax.plot(
            sizes,
            values,
            marker=MARKERS[index],
            linestyle=LINESTYLES[index],
            color=COLORS[index],
            label=label,
        )
    ax.set_xscale("log", base=2)
    ax.set_xticks(DATA_SIZES_MIB)
    ax.get_xaxis().set_major_formatter(ScalarFormatter())
    ax.set_xlabel("Data size (MiB, log2 scale)")
    ax.set_ylabel("Mean throughput (MiB/s)")
    ax.set_title("AES-CTR Throughput vs Data Size")
    ax.set_ylim(bottom=0)
    ax.legend()
    save_figure(fig, figures_dir / "throughput_vs_data_size.png")

    overhead_rows = table_data["overhead_rows"]
    overhead_values = [float(row["overhead_percent"]) for row in overhead_rows]
    fig, ax = plt.subplots()
    bars = ax.bar(
        [str(size) for size in DATA_SIZES_MIB],
        overhead_values,
        color="#56B4E9",
        edgecolor="black",
        linewidth=0.6,
    )
    ax.axhline(0.0, color="black", linewidth=0.9)
    ax.bar_label(bars, fmt="%.2f%%", padding=3, fontsize=8)
    ax.set_xlabel("Data size (MiB)")
    ax.set_ylabel("OpenMP 1-thread overhead vs V0 (%)")
    ax.set_title("OpenMP 1-Thread Runtime Overhead")
    save_figure(fig, figures_dir / "openmp_1thread_overhead.png")

    variability_rows = table_data["variability_rows"]
    labels = ["Seq", "OMP 1", "OMP 2", "OMP 4", "OMP 8", "OMP 16"]
    matrix = np.empty((len(DATA_SIZES_MIB), len(labels)), dtype=np.float64)
    for row_index, size in enumerate(DATA_SIZES_MIB):
        matching = [
            row
            for row in variability_rows
            if int(row["data_size_mib"]) == size
        ]
        sequential = next(row for row in matching if row["implementation"] == "sequential")
        matrix[row_index, 0] = float(sequential["cv_percent"])
        for column_index, thread_count in enumerate(THREAD_COUNTS, start=1):
            current = next(
                row
                for row in matching
                if row["implementation"] == "openmp"
                and int(row["threads"]) == thread_count
            )
            matrix[row_index, column_index] = float(current["cv_percent"])

    fig, ax = plt.subplots(figsize=(8.4, 4.8))
    image = ax.imshow(matrix, cmap="viridis", aspect="auto")
    for row_index in range(matrix.shape[0]):
        for column_index in range(matrix.shape[1]):
            value = matrix[row_index, column_index]
            color = "white" if value > np.max(matrix) * 0.55 else "black"
            ax.text(
                column_index,
                row_index,
                f"{value:.2f}%",
                ha="center",
                va="center",
                color=color,
                fontsize=8,
            )
    ax.set_xticks(range(len(labels)), labels=labels)
    ax.set_yticks(range(len(DATA_SIZES_MIB)), labels=[f"{size} MiB" for size in DATA_SIZES_MIB])
    ax.set_xlabel("Implementation / thread count")
    ax.set_ylabel("Data size")
    ax.set_title("Runtime Variability (Coefficient of Variation)")
    colorbar = fig.colorbar(image, ax=ax)
    colorbar.set_label("CV (%)")
    save_figure(fig, figures_dir / "variability_cv.png")


def format_markdown_table(headers: list[str], rows: list[list[str]]) -> str:
    output = ["| " + " | ".join(headers) + " |"]
    output.append("|" + "|".join(["---"] * len(headers)) + "|")
    output.extend("| " + " | ".join(row) + " |" for row in rows)
    return "\n".join(output)


def write_performance_summary(
    path: Path,
    metrics: dict[ConfigKey, dict[str, float | int]],
    table_data: dict[str, object],
) -> None:
    headers = ["Size", "V0", "OMP 1", "OMP 2", "OMP 4", "OMP 8", "OMP 16"]

    def rows_for(column: str, multiplier: float = 1.0, suffix: str = "") -> list[list[str]]:
        rows: list[list[str]] = []
        for size in DATA_SIZES_MIB:
            values = [metric(metrics, "sequential", size, 0, column) * multiplier]
            values.extend(
                metric(metrics, "openmp", size, threads, column) * multiplier
                for threads in THREAD_COUNTS
            )
            rows.append([f"{size} MiB"] + [f"{value:.3f}{suffix}" for value in values])
        return rows

    speedup_rows: list[list[str]] = []
    efficiency_rows: list[list[str]] = []
    for size in DATA_SIZES_MIB:
        speedups = [
            metric(metrics, "openmp", size, threads, "speedup_vs_seq")
            for threads in THREAD_COUNTS
        ]
        efficiencies = [
            metric(metrics, "openmp", size, threads, "parallel_efficiency") * 100.0
            for threads in THREAD_COUNTS
        ]
        speedup_rows.append([f"{size} MiB", "1.000"] + [f"{value:.3f}" for value in speedups])
        efficiency_rows.append([f"{size} MiB", "100.00%"] + [f"{value:.2f}%" for value in efficiencies])

    overhead_rows = [
        [f"{row['data_size_mib']} MiB", f"{float(row['overhead_percent']):.3f}%"]
        for row in table_data["overhead_rows"]
    ]
    best_rows = [
        [
            f"{row['data_size_mib']} MiB",
            f"{row['min_runtime_implementation']} / {row['min_runtime_threads']} threads",
            f"{float(row['min_mean_runtime_ms']):.3f}",
            f"{row['max_throughput_implementation']} / {row['max_throughput_threads']} threads",
            f"{float(row['max_mean_throughput_mib_s']):.3f}",
            f"{row['max_speedup_implementation']} / {row['max_speedup_threads']} threads",
            f"{float(row['max_speedup_vs_seq']):.3f}",
        ]
        for row in table_data["best_rows"]
    ]

    minimum_cv = table_data["minimum_cv_row"]
    maximum_cv = table_data["maximum_cv_row"]
    content = f"""# AES-CTR performance summary

All values are derived from the immutable Milestone 4 raw dataset. V0 is the
dedicated sequential baseline. These tables describe this benchmark dataset;
they do not establish a universally optimal configuration.

## Mean runtime (ms)

{format_markdown_table(headers, rows_for('mean_time_ms'))}

## Speedup versus V0

{format_markdown_table(headers, speedup_rows)}

## Parallel efficiency

{format_markdown_table(headers, efficiency_rows)}

## Mean throughput (MiB/s)

{format_markdown_table(headers, rows_for('mean_throughput_mib_s'))}

## OpenMP one-thread overhead

{format_markdown_table(['Size', 'Overhead vs V0'], overhead_rows)}

## Best observed configuration by size

{format_markdown_table(['Size', 'Min-runtime config', 'Mean ms', 'Max-throughput config', 'Mean MiB/s', 'Max-speedup config', 'Speedup'], best_rows)}

## Measurement variability extremes

- Lowest CV: {minimum_cv['implementation']}, {minimum_cv['data_size_mib']} MiB,
  {minimum_cv['threads']} thread(s): {float(minimum_cv['cv_percent']):.6f}%.
- Highest CV: {maximum_cv['implementation']}, {maximum_cv['data_size_mib']} MiB,
  {maximum_cv['threads']} thread(s): {float(maximum_cv['cv_percent']):.6f}%.
"""
    path.write_text(content, encoding="utf-8")


def write_verification(
    path: Path,
    raw_hash_before: str,
    raw_hash_after: str,
    maximum_absolute_difference: float,
    maximum_relative_difference: float,
    metrics: dict[ConfigKey, dict[str, float | int]],
) -> None:
    openmp_keys = [key for key in metrics if key.implementation == "openmp"]
    slower_than_seq = [
        key for key in openmp_keys if float(metrics[key]["speedup_vs_seq"]) < 1.0
    ]
    superlinear = [
        key
        for key in openmp_keys
        if float(metrics[key]["speedup_vs_seq"]) > key.threads_actual
    ]
    content = f"""status=PASS
raw_sha256_before={raw_hash_before}
raw_sha256_after={raw_hash_after}
raw_unchanged={str(raw_hash_before == raw_hash_after).lower()}
raw_samples={EXPECTED_RAW_ROWS}
configurations={EXPECTED_CONFIGURATIONS}
measured_runs_per_configuration={EXPECTED_RUNS}
milestone4_validation=PASS
summary_verification=PASS
maximum_summary_absolute_difference={maximum_absolute_difference:.12g}
maximum_summary_relative_difference={maximum_relative_difference:.12g}
openmp_configurations_with_speedup_below_1={len(slower_than_seq)}
openmp_configurations_with_speedup_above_thread_count={len(superlinear)}
"""
    path.write_text(content, encoding="utf-8")


def main() -> int:
    args = parse_args()
    for path in (args.raw, args.summary, args.validation):
        if not path.is_file():
            raise FileNotFoundError(path)

    raw_hash_before = sha256(args.raw)
    rows = load_raw(args.raw)
    validate_dataset(rows, args.validation)
    supplied_summary = load_summary(args.summary)
    recalculated = recompute_summary(rows)
    maximum_absolute_difference, maximum_relative_difference = verify_summary(
        recalculated, supplied_summary
    )

    table_data = generate_tables(recalculated, args.tables_dir)
    generate_plots(recalculated, table_data, args.figures_dir)
    write_performance_summary(
        args.tables_dir / "performance_summary.md", recalculated, table_data
    )

    raw_hash_after = sha256(args.raw)
    if raw_hash_before != raw_hash_after:
        raise RuntimeError("raw benchmark CSV changed during analysis")
    write_verification(
        args.tables_dir / "analysis_verification.txt",
        raw_hash_before,
        raw_hash_after,
        maximum_absolute_difference,
        maximum_relative_difference,
        recalculated,
    )

    cv_rows = table_data["variability_rows"]
    minimum_cv = table_data["minimum_cv_row"]
    maximum_cv = table_data["maximum_cv_row"]
    all_raw_times = [row.time_ms for row in rows]
    all_raw_throughputs = [row.throughput_mib_s for row in rows]
    openmp_keys = [key for key in recalculated if key.implementation == "openmp"]
    below_one = sum(
        float(recalculated[key]["speedup_vs_seq"]) < 1.0 for key in openmp_keys
    )
    superlinear = sum(
        float(recalculated[key]["speedup_vs_seq"]) > key.threads_actual
        for key in openmp_keys
    )

    print("Performance analysis: PASS")
    print(f"Raw SHA-256 unchanged: {raw_hash_after}")
    print(f"Raw samples: {len(rows)}")
    print(f"Configurations: {len(recalculated)}")
    print(f"Summary verification: PASS (max abs diff {maximum_absolute_difference:.3g})")
    print(f"Figures generated: {len(list(args.figures_dir.glob('*.png')))}")
    print(f"Variability rows: {len(cv_rows)}")
    print(
        "Lowest CV: "
        f"{minimum_cv['implementation']} {minimum_cv['data_size_mib']} MiB "
        f"threads={minimum_cv['threads']} CV={float(minimum_cv['cv_percent']):.6f}%"
    )
    print(
        "Highest CV: "
        f"{maximum_cv['implementation']} {maximum_cv['data_size_mib']} MiB "
        f"threads={maximum_cv['threads']} CV={float(maximum_cv['cv_percent']):.6f}%"
    )
    print(f"Speedup < 1 configurations: {below_one}")
    print(f"Superlinear configurations: {superlinear}")
    print(f"Raw time range: {min(all_raw_times):.6f}..{max(all_raw_times):.6f} ms")
    print(
        "Raw throughput range: "
        f"{min(all_raw_throughputs):.6f}..{max(all_raw_throughputs):.6f} MiB/s"
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"Analysis failed: {error}", file=sys.stderr)
        raise SystemExit(1)
