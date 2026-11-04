#!/usr/bin/env python3
"""Create project-specific diagrams for the compact visual explainer."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "docs" / "report" / "visual_assets"
BLUE = "#2F5597"
LIGHT_BLUE = "#D9EAF7"
GREEN = "#009E73"
LIGHT_GREEN = "#E8F3EC"
ORANGE = "#E69F00"
LIGHT_ORANGE = "#FFF1D6"
RED = "#C0392B"
PURPLE = "#8E5EA2"
LIGHT_PURPLE = "#F3E8F6"
GRAY = "#5B6573"


def setup() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "Liberation Sans",
            "font.size": 11,
            "figure.dpi": 120,
            "savefig.dpi": 240,
        }
    )


def box(ax, xy, width, height, text, face=LIGHT_BLUE, edge=BLUE, size=11):
    patch = FancyBboxPatch(
        xy,
        width,
        height,
        boxstyle="round,pad=0.02,rounding_size=0.025",
        facecolor=face,
        edgecolor=edge,
        linewidth=1.5,
    )
    ax.add_patch(patch)
    ax.text(
        xy[0] + width / 2,
        xy[1] + height / 2,
        text,
        ha="center",
        va="center",
        fontsize=size,
        wrap=True,
    )
    return patch


def arrow(ax, start, end, color=GRAY, scale=15):
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>",
            mutation_scale=scale,
            linewidth=1.5,
            color=color,
        )
    )


def save(fig, filename):
    fig.savefig(OUTPUT / filename, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def overview_pipeline() -> None:
    fig, ax = plt.subplots(figsize=(10.8, 4.8))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    labels = [
        "Ảnh RGB",
        "Byte RGB\nR G B R G B…",
        "AES-CTR\nkhối 16 byte",
        "V0 tuần tự\nhoặc V1 OpenMP",
        "Byte bản mã\nRGB",
        "Giải mã CTR",
        "Ảnh khôi phục",
    ]
    colors = ["#FFFFFF", LIGHT_BLUE, LIGHT_GREEN, LIGHT_PURPLE, LIGHT_ORANGE, LIGHT_GREEN, "#FFFFFF"]
    xs = [0.01, 0.15, 0.30, 0.45, 0.61, 0.76, 0.89]
    widths = [0.10, 0.12, 0.12, 0.13, 0.12, 0.11, 0.10]
    for index, (x, width, label, color) in enumerate(zip(xs, widths, labels, colors)):
        box(ax, (x, 0.40), width, 0.23, label, color, size=9.5)
        if index + 1 < len(xs):
            arrow(ax, (x + width, 0.515), (xs[index + 1], 0.515), scale=12)
    ax.text(
        0.5,
        0.85,
        "Câu hỏi nghiên cứu: xử lý đồng thời các khối CTR độc lập có giảm thời gian chạy?",
        ha="center",
        fontsize=13,
        fontweight="bold",
        color=BLUE,
    )
    ax.text(
        0.5,
        0.15,
        "Đầu vào thay đổi theo kích thước dữ liệu và số luồng; đầu ra phải giống hệt bản tuần tự.",
        ha="center",
        fontsize=11,
    )
    save(fig, "overview_pipeline.png")


def sequential_blocks() -> None:
    fig, ax = plt.subplots(figsize=(10.2, 3.6))
    ax.set_xlim(-0.7, 8.9)
    ax.set_ylim(-0.4, 2.8)
    ax.axis("off")
    colors = [LIGHT_BLUE, LIGHT_GREEN] * 4
    for index in range(8):
        ax.add_patch(
            FancyBboxPatch(
                (index, 1.05),
                0.72,
                0.72,
                boxstyle="round,pad=0.02",
                facecolor=colors[index],
                edgecolor=BLUE,
                linewidth=1.3,
            )
        )
        ax.text(index + 0.36, 1.41, f"B{index}", ha="center", va="center", fontweight="bold")
        if index < 7:
            arrow(ax, (index + 0.74, 1.41), (index + 0.98, 1.41), scale=12)
    ax.text(-0.55, 1.41, "CPU\nluồng 0", ha="center", va="center", fontweight="bold", color=PURPLE)
    arrow(ax, (-0.15, 1.41), (-0.02, 1.41), PURPLE, 12)
    ax.text(3.85, 2.25, "V0: một luồng xử lý các khối lần lượt", ha="center", fontsize=14, fontweight="bold")
    ax.text(3.85, 0.35, "B0 hoàn thành rồi mới đến B1, B2, …", ha="center", fontsize=11, color=GRAY)
    save(fig, "sequential_blocks.png")


def exact_parallelization() -> None:
    fig, ax = plt.subplots(figsize=(10.8, 5.7))
    ax.set_xlim(-0.4, 8.5)
    ax.set_ylim(-0.2, 5.5)
    ax.axis("off")
    ax.text(4.0, 5.12, "CHÍNH XÁC CÁI GÌ ĐƯỢC SONG SONG HÓA?", ha="center", fontsize=15, fontweight="bold", color=BLUE)
    ax.text(-0.25, 4.23, "Tuần tự", ha="left", fontweight="bold", fontsize=12)
    for i in range(8):
        ax.add_patch(Rectangle((i, 3.83), 0.72, 0.62, facecolor=LIGHT_BLUE, edgecolor=BLUE))
        ax.text(i + 0.36, 4.14, f"B{i}", ha="center", va="center", fontweight="bold")
        if i < 7:
            arrow(ax, (i + 0.73, 4.14), (i + 0.98, 4.14), scale=10)
    colors = ["#56B4E9", "#E69F00", "#009E73", "#CC79A7"]
    for thread in range(4):
        y = 3.0 - thread * 0.64
        ax.text(0.05, y + 0.25, f"Luồng {thread}", ha="left", va="center", fontweight="bold", color=colors[thread])
        for local, block_index in enumerate((2 * thread, 2 * thread + 1)):
            x = 1.35 + local * 1.0
            ax.add_patch(Rectangle((x, y), 0.76, 0.50, facecolor=colors[thread], edgecolor="black", alpha=0.82))
            ax.text(x + 0.38, y + 0.25, f"B{block_index}", ha="center", va="center", fontweight="bold", color="white")
    box(ax, (4.05, 0.72), 4.05, 2.55,
        "MỘT ITERATION OPENMP\n=\nMỘT KHỐI AES-CTR ĐỘC LẬP\n=\n16 BYTE",
        LIGHT_ORANGE, ORANGE, 15)
    ax.text(1.45, 3.44, "V1: 4 luồng xử lý các nhóm khối đồng thời", fontsize=12, fontweight="bold")
    ax.text(4.0, 0.22, "Không song song hóa các vòng AES, pixel, hàng ảnh hoặc kênh màu.", ha="center", fontsize=11.5, color=RED, fontweight="bold")
    save(fig, "exact_parallelization.png")


def shared_private_memory() -> None:
    fig, ax = plt.subplots(figsize=(10.4, 5.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    box(ax, (0.13, 0.64), 0.74, 0.25,
        "DÙNG CHUNG (SHARED)\ninput: chỉ đọc   |   output: vùng ghi tách biệt\nAES expanded key: bất biến   |   initial counter: chỉ đọc",
        LIGHT_BLUE, BLUE, 11.5)
    colors = ["#56B4E9", "#E69F00", "#009E73"]
    for thread, x in enumerate((0.04, 0.36, 0.68)):
        box(ax, (x, 0.14), 0.28, 0.29,
            f"RIÊNG CỦA LUỒNG {thread}\nblock_index\noffset, bytes_in_block\ncounter, keystream\nAES state, byte_index",
            "#FFFFFF", colors[thread], 10.5)
        arrow(ax, (x + 0.14, 0.64), (x + 0.14, 0.45), colors[thread], 12)
    ax.set_title("Ranh giới dữ liệu trong vùng song song OpenMP", fontsize=14, fontweight="bold")
    save(fig, "shared_private_memory.png")


def race_free_output() -> None:
    fig, ax = plt.subplots(figsize=(10.4, 4.4))
    ax.set_xlim(-0.6, 49)
    ax.set_ylim(-0.3, 4.3)
    ax.axis("off")
    colors = ["#56B4E9", "#E69F00", "#009E73"]
    starts = [0, 16, 32]
    for thread, (start, color) in enumerate(zip(starts, colors)):
        ax.add_patch(Rectangle((start, 1.55), 15.6, 0.95, facecolor=color, edgecolor="black", alpha=0.83))
        ax.text(start + 7.8, 2.03, f"Luồng {thread}: output[{start}…{start + 15}]", ha="center", va="center", color="white", fontweight="bold")
        ax.text(start + 7.8, 1.18, f"Khối B{thread}", ha="center", fontweight="bold", color=color)
    ax.text(24, 3.58, "Ba vùng ghi không giao nhau", ha="center", fontsize=15, fontweight="bold", color=GREEN)
    ax.text(24, 0.35, "Không cần mutex / atomic / critical / lock", ha="center", fontsize=13, fontweight="bold", color=BLUE)
    ax.plot([15.8, 15.8], [1.25, 2.78], "--", color=GRAY)
    ax.plot([31.8, 31.8], [1.25, 2.78], "--", color=GRAY)
    save(fig, "race_free_output.png")


def rgb_openmp_pipeline() -> None:
    fig, ax = plt.subplots(figsize=(10.8, 5.5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    box(ax, (0.02, 0.70), 0.20, 0.17, "Ảnh RGB\n1086 × 1448 × 3", "#FFFFFF", BLUE, 11)
    box(ax, (0.29, 0.70), 0.20, 0.17, "4.717.584 byte\nRGBRGBRGB…", LIGHT_BLUE, BLUE, 11)
    box(ax, (0.56, 0.70), 0.20, 0.17, "294.849 khối\nB0 … B294848", LIGHT_GREEN, GREEN, 11)
    box(ax, (0.82, 0.70), 0.16, 0.17, "schedule\n(static)", LIGHT_PURPLE, PURPLE, 11)
    for a, b in ((0.22, 0.29), (0.49, 0.56), (0.76, 0.82)):
        arrow(ax, (a, 0.785), (b, 0.785), scale=12)
    colors = ["#56B4E9", "#E69F00", "#009E73", "#CC79A7"]
    for thread, x in enumerate((0.02, 0.27, 0.52, 0.77)):
        box(ax, (x, 0.22), 0.20, 0.22, f"Luồng {thread}\nnhóm chỉ số khối\nriêng biệt", "#FFFFFF", colors[thread], 10.5)
        arrow(ax, (0.90, 0.69), (x + 0.10, 0.46), colors[thread], 10)
    ax.text(0.5, 0.08, "Đơn vị chia việc: chỉ số khối AES — không phải hàng, pixel hay kênh RGB", ha="center", fontsize=12, fontweight="bold", color=RED)
    ax.set_title("Từ ảnh RGB đến công việc OpenMP", fontsize=14.5, fontweight="bold")
    save(fig, "rgb_openmp_pipeline.png")


def main() -> None:
    setup()
    overview_pipeline()
    sequential_blocks()
    exact_parallelization()
    shared_private_memory()
    race_free_output()
    rgb_openmp_pipeline()
    print(f"Created visual explainer diagrams in {OUTPUT}")


if __name__ == "__main__":
    main()
