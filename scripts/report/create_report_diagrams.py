#!/usr/bin/env python3
"""Create original Vietnamese diagrams for the final academic report."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "docs" / "report" / "assets"
BLUE = "#2F5597"
LIGHT_BLUE = "#D9EAF7"
ORANGE = "#E69F00"
GREEN = "#009E73"
RED = "#D55E00"
PURPLE = "#8E5EA2"
GRAY = "#5B6573"


def setup() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "Liberation Serif",
            "font.size": 11,
            "figure.dpi": 120,
            "savefig.dpi": 300,
        }
    )


def box(ax, xy, width, height, text, color=LIGHT_BLUE, edge=BLUE, fontsize=11):
    patch = FancyBboxPatch(
        xy,
        width,
        height,
        boxstyle="round,pad=0.02,rounding_size=0.025",
        linewidth=1.4,
        edgecolor=edge,
        facecolor=color,
    )
    ax.add_patch(patch)
    ax.text(
        xy[0] + width / 2,
        xy[1] + height / 2,
        text,
        ha="center",
        va="center",
        fontsize=fontsize,
        wrap=True,
    )
    return patch


def arrow(ax, start, end, color=GRAY):
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>",
            mutation_scale=14,
            linewidth=1.3,
            color=color,
        )
    )


def save(fig, name):
    fig.savefig(OUTPUT / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def aes_rounds() -> None:
    fig, ax = plt.subplots(figsize=(7.2, 8.5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    box(ax, (0.20, 0.88), 0.60, 0.075, "Khối bản rõ 128 bit", "#FFFFFF")
    box(ax, (0.20, 0.76), 0.60, 0.075, "AddRoundKey ban đầu", LIGHT_BLUE)
    box(
        ax,
        (0.12, 0.43),
        0.76,
        0.24,
        "9 vòng chính\n\nSubBytes  →  ShiftRows\n↓\nMixColumns  →  AddRoundKey",
        "#E8F3EC",
        GREEN,
        12,
    )
    box(
        ax,
        (0.12, 0.17),
        0.76,
        0.17,
        "Vòng cuối\n\nSubBytes  →  ShiftRows  →  AddRoundKey\n(không có MixColumns)",
        "#FFF1D6",
        ORANGE,
        11,
    )
    box(ax, (0.20, 0.03), 0.60, 0.075, "Khối mã 128 bit", "#FFFFFF")
    for y1, y2 in ((0.88, 0.835), (0.76, 0.715), (0.43, 0.385), (0.17, 0.125)):
        arrow(ax, (0.50, y1), (0.50, y2))
    ax.text(
        0.92,
        0.80,
        "Khóa 128 bit\n→ mở rộng thành\n11 khóa vòng\n(176 byte)",
        ha="center",
        va="center",
        fontsize=10,
        color=BLUE,
    )
    arrow(ax, (0.88, 0.77), (0.80, 0.795), BLUE)
    ax.set_title("Cấu trúc mã hóa một khối AES-128", fontsize=15, fontweight="bold")
    save(fig, "aes_round_structure.png")


def ctr_workflow() -> None:
    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    for index, x in enumerate((0.04, 0.36, 0.68)):
        box(ax, (x, 0.72), 0.24, 0.12, f"Bộ đếm C₀ + {index}", "#FFFFFF")
        box(ax, (x, 0.48), 0.24, 0.12, "AES-128 với khóa K", LIGHT_BLUE)
        box(ax, (x, 0.27), 0.24, 0.10, f"Dòng khóa S{index}", "#E8F3EC", GREEN)
        box(ax, (x, 0.05), 0.24, 0.10, f"C{index} = P{index} XOR S{index}", "#FFF1D6", ORANGE)
        arrow(ax, (x + 0.12, 0.72), (x + 0.12, 0.61))
        arrow(ax, (x + 0.12, 0.48), (x + 0.12, 0.38))
        arrow(ax, (x + 0.12, 0.27), (x + 0.12, 0.16))
        ax.text(x + 0.28, 0.205, f"P{index}", fontsize=11, color=RED)
        arrow(ax, (x + 0.28, 0.20), (x + 0.245, 0.105), RED)
    ax.text(
        0.5,
        0.92,
        "Mỗi bộ đếm được suy ra trực tiếp từ chỉ số khối; các cột độc lập",
        ha="center",
        fontsize=12,
        fontweight="bold",
        color=BLUE,
    )
    save(fig, "ctr_parallel_workflow.png")


def architecture() -> None:
    fig, ax = plt.subplots(figsize=(9.4, 7.0))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    box(ax, (0.05, 0.82), 0.36, 0.11, "Dữ liệu nhị phân / ảnh PNG", "#FFFFFF")
    box(ax, (0.59, 0.82), 0.36, 0.11, "Bộ sinh dữ liệu benchmark", "#FFFFFF")
    box(ax, (0.05, 0.62), 0.36, 0.11, "I/O nhị phân và module ảnh RGB", LIGHT_BLUE)
    box(ax, (0.59, 0.62), 0.36, 0.11, "Bộ đệm byte xác định trong RAM", LIGHT_BLUE)
    box(ax, (0.32, 0.42), 0.36, 0.11, "Lõi AES-128 + sinh bộ đếm CTR", "#E8F3EC", GREEN)
    box(ax, (0.05, 0.22), 0.36, 0.11, "V0: AES-CTR tuần tự", "#FFF1D6", ORANGE)
    box(ax, (0.59, 0.22), 0.36, 0.11, "V1: AES-CTR OpenMP", "#F3E8F6", PURPLE)
    box(ax, (0.32, 0.03), 0.36, 0.11, "Xác minh đúng đắn, benchmark và demo", "#FFFFFF")
    arrow(ax, (0.23, 0.82), (0.23, 0.74))
    arrow(ax, (0.77, 0.82), (0.77, 0.74))
    arrow(ax, (0.23, 0.62), (0.42, 0.54))
    arrow(ax, (0.77, 0.62), (0.58, 0.54))
    arrow(ax, (0.42, 0.42), (0.23, 0.34))
    arrow(ax, (0.58, 0.42), (0.77, 0.34))
    arrow(ax, (0.23, 0.22), (0.42, 0.14))
    arrow(ax, (0.77, 0.22), (0.58, 0.14))
    ax.set_title("Kiến trúc tổng thể của hệ thống", fontsize=15, fontweight="bold")
    save(fig, "system_architecture.png")


def openmp_distribution() -> None:
    fig, ax = plt.subplots(figsize=(11.2, 4.8))
    ax.set_xlim(-0.8, 16.2)
    ax.set_ylim(-0.6, 4.5)
    ax.axis("off")
    colors = ("#56B4E9", "#E69F00", "#009E73", "#CC79A7")
    for index in range(16):
        thread = index // 4
        ax.add_patch(
            Rectangle((index, 2.6), 0.92, 0.72, facecolor=colors[thread], edgecolor="black")
        )
        ax.text(index + 0.46, 2.96, f"B{index}", ha="center", va="center", fontsize=9)
    for thread in range(4):
        x = thread * 4 + 1.9
        ax.text(x, 1.62, f"Luồng {thread}", ha="center", fontweight="bold", color=colors[thread])
        arrow(ax, (x, 2.48), (x, 1.90), colors[thread])
        ax.text(x, 1.15, "4 khối liên tiếp\n(schedule(static))", ha="center", fontsize=10)
    ax.text(
        7.5,
        4.05,
        "Mỗi vòng lặp xử lý một khối AES-CTR 16 byte",
        ha="center",
        fontsize=14,
        fontweight="bold",
    )
    ax.text(
        7.5,
        0.10,
        "Các luồng đọc chung đầu vào/khóa, nhưng ghi vào các vùng đầu ra không giao nhau",
        ha="center",
        fontsize=11,
        color=BLUE,
    )
    save(fig, "openmp_block_distribution.png")


def benchmark_pipeline() -> None:
    fig, ax = plt.subplots(figsize=(10.8, 4.3))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    labels = (
        "Sinh dữ liệu\nxác định",
        "Kiểm tra V0 = V1",
        "2 lượt\nkhởi động",
        "10 lượt đo\nsteady_clock",
        "Raw CSV\n300 mẫu",
        "Xác minh +\nthống kê + hình",
    )
    colors = ("#FFFFFF", LIGHT_BLUE, "#E8F3EC", "#FFF1D6", "#F3E8F6", "#FFFFFF")
    xs = (0.02, 0.19, 0.36, 0.53, 0.70, 0.87)
    for index, (x, label) in enumerate(zip(xs, labels)):
        box(ax, (x, 0.39), 0.12, 0.23, label, colors[index], fontsize=10)
        if index < len(xs) - 1:
            arrow(ax, (x + 0.12, 0.505), (xs[index + 1], 0.505))
    ax.text(
        0.5,
        0.82,
        "Quy trình benchmark chính thức và phân tích dữ liệu",
        ha="center",
        fontsize=14,
        fontweight="bold",
    )
    ax.text(
        0.5,
        0.17,
        "Vùng đo chỉ gồm phép biến đổi AES-CTR; không gồm sinh dữ liệu, mở rộng khóa hoặc I/O tệp",
        ha="center",
        fontsize=10.5,
        color=BLUE,
    )
    save(fig, "benchmark_pipeline.png")


def rgb_mapping() -> None:
    fig, ax = plt.subplots(figsize=(10.8, 4.8))
    ax.set_xlim(-0.4, 18.0)
    ax.set_ylim(-0.5, 4.7)
    ax.axis("off")
    channel_colors = {"R": "#E76F51", "G": "#70AD47", "B": "#5B9BD5"}
    channels = ["R", "G", "B"] * 6
    for index, channel in enumerate(channels):
        ax.add_patch(
            Rectangle((index, 2.5), 0.9, 0.72, facecolor=channel_colors[channel], edgecolor="white")
        )
        ax.text(index + 0.45, 2.86, channel, ha="center", va="center", color="white", fontweight="bold")
    ax.plot([16, 16], [2.25, 3.52], linestyle="--", color="black", linewidth=1.5)
    ax.text(8.0, 3.70, "Khối AES 0: 16 byte", ha="center", fontsize=12, fontweight="bold")
    ax.text(17.0, 3.70, "Khối AES 1", ha="center", fontsize=12, fontweight="bold")
    ax.text(16.0, 1.92, "Biên khối nằm giữa R và G của một pixel", ha="center", color=RED)
    arrow(ax, (16.0, 2.0), (16.0, 2.42), RED)
    ax.text(
        8.5,
        0.65,
        "AES-CTR xử lý luồng byte; biên 16 byte không cần trùng biên pixel 3 byte",
        ha="center",
        fontsize=12,
        color=BLUE,
    )
    ax.set_title("Ánh xạ bộ đệm RGB vào các khối AES-CTR", fontsize=15, fontweight="bold")
    save(fig, "rgb_aes_mapping.png")


def rgb_comparison() -> None:
    paths = [
        ROOT / "results" / "demo" / "original_rgb.png",
        ROOT / "results" / "demo" / "encrypted_rgb.png",
        ROOT / "results" / "demo" / "recovered_rgb.png",
    ]
    labels = ["Ảnh RGB gốc", "Trực quan hóa bản mã RGB", "Ảnh RGB khôi phục"]
    images = [Image.open(path).convert("RGB") for path in paths]
    target_height = 1050
    resized = []
    for image in images:
        width = round(image.width * target_height / image.height)
        resized.append(image.resize((width, target_height), Image.Resampling.LANCZOS))
    gap = 28
    label_height = 86
    canvas_width = sum(image.width for image in resized) + gap * 2
    canvas = Image.new("RGB", (canvas_width, target_height + label_height), "white")
    draw = ImageDraw.Draw(canvas)
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font = ImageFont.truetype(font_path, 30)
    x = 0
    for label, image in zip(labels, resized):
        canvas.paste(image, (x, label_height))
        bbox = draw.textbbox((0, 0), label, font=font)
        text_width = bbox[2] - bbox[0]
        draw.text((x + (image.width - text_width) / 2, 24), label, fill="black", font=font)
        x += image.width + gap
    canvas.save(OUTPUT / "rgb_demo_comparison_report.png", dpi=(300, 300))


def main() -> None:
    setup()
    aes_rounds()
    ctr_workflow()
    architecture()
    openmp_distribution()
    benchmark_pipeline()
    rgb_mapping()
    rgb_comparison()
    print(f"Created report diagrams in {OUTPUT}")


if __name__ == "__main__":
    main()
