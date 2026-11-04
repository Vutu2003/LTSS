#!/usr/bin/env python3
"""Validate RGB demo outputs and create presentation/report artifacts."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo-dir", type=Path, required=True)
    parser.add_argument("--metrics", type=Path, required=True)
    parser.add_argument("--thread-verification", type=Path, required=True)
    parser.add_argument("--table-output", type=Path, required=True)
    return parser.parse_args()


def read_key_values(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line or "=" not in line:
            raise ValueError(f"{path}:{line_number}: expected key=value")
        key, value = line.split("=", 1)
        values[key] = value
    return values


def load_rgb(path: Path) -> tuple[Image.Image, bytes]:
    with Image.open(path) as source:
        if source.mode != "RGB":
            raise ValueError(f"generated image is not RGB: {path} ({source.mode})")
        image = source.copy()
    return image, image.tobytes()


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make_comparison(
    original: Image.Image,
    encrypted: Image.Image,
    recovered: Image.Image,
    output: Path,
) -> None:
    labels = ("Original RGB", "Encrypted RGB visualization", "Recovered RGB")
    images = (original, encrypted, recovered)
    label_height = 46
    gap = 12
    canvas = Image.new(
        "RGB",
        (original.width * 3 + gap * 2, original.height + label_height),
        "white",
    )
    draw = ImageDraw.Draw(canvas)
    for index, (label, image) in enumerate(zip(labels, images)):
        x = index * (original.width + gap)
        canvas.paste(image, (x, label_height))
        box = draw.textbbox((0, 0), label)
        text_width = box[2] - box[0]
        draw.text((x + (original.width - text_width) / 2, 14), label, fill="black")
    canvas.save(output, format="PNG", optimize=False)


def make_histograms(original: np.ndarray, encrypted: np.ndarray, output: Path) -> None:
    colors = ("#D55E00", "#009E73", "#0072B2")
    labels = ("R", "G", "B")
    fig, axes = plt.subplots(3, 1, figsize=(9, 7.2), sharex=True)
    values = np.arange(256)
    for channel, axis in enumerate(axes):
        original_counts = np.bincount(original[:, channel], minlength=256)
        encrypted_counts = np.bincount(encrypted[:, channel], minlength=256)
        axis.plot(values, original_counts, color=colors[channel], label=f"Original {labels[channel]}")
        axis.plot(values, encrypted_counts, color="black", alpha=0.78,
                  label=f"Ciphertext {labels[channel]}")
        axis.set_ylabel("Count")
        axis.grid(True, linestyle=":", alpha=0.3)
        axis.legend(fontsize=8)
    axes[-1].set_xlabel("8-bit channel value")
    fig.suptitle("Original and Ciphertext RGB Channel Histograms")
    fig.tight_layout()
    fig.savefig(output, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    args = parse_args()
    original_image, original_bytes = load_rgb(args.demo_dir / "original_rgb.png")
    encrypted_image, encrypted_bytes = load_rgb(args.demo_dir / "encrypted_rgb.png")
    recovered_image, recovered_bytes = load_rgb(args.demo_dir / "recovered_rgb.png")

    if not (original_image.size == encrypted_image.size == recovered_image.size):
        raise ValueError("original, encrypted, and recovered image dimensions differ")
    if len(original_bytes) != original_image.width * original_image.height * 3:
        raise ValueError("original RGB byte count is not width * height * 3")

    original = np.frombuffer(original_bytes, dtype=np.uint8).reshape(-1, 3)
    encrypted = np.frombuffer(encrypted_bytes, dtype=np.uint8).reshape(-1, 3)
    recovered = np.frombuffer(recovered_bytes, dtype=np.uint8).reshape(-1, 3)
    mismatch_mask = original != recovered
    mismatched_channels = int(np.count_nonzero(mismatch_mask))
    mismatched_pixels = int(np.count_nonzero(np.any(mismatch_mask, axis=1)))
    difference = original.astype(np.int32) - recovered.astype(np.int32)
    mse = float(np.mean(difference * difference))

    if mismatched_channels != 0 or mismatched_pixels != 0 or mse != 0.0:
        raise ValueError("recovered RGB pixels are not byte-identical to original")
    if original_bytes == encrypted_bytes:
        raise ValueError("ciphertext visualization equals original RGB bytes")

    metrics = read_key_values(args.metrics)
    required_metrics = {
        "width", "height", "channels", "rgb_bytes", "aes_blocks",
        "ciphertexts_identical", "mismatched_rgb_bytes", "mismatched_pixels", "mse",
    }
    missing = required_metrics - metrics.keys()
    if missing:
        raise ValueError(f"metrics file is missing: {', '.join(sorted(missing))}")
    if metrics["ciphertexts_identical"] != "true":
        raise ValueError("C++ demo reported sequential/OpenMP mismatch")
    if int(metrics["width"]) != original_image.width or int(metrics["height"]) != original_image.height:
        raise ValueError("metrics dimensions do not match output images")
    if int(metrics["mismatched_rgb_bytes"]) != 0 or int(metrics["mismatched_pixels"]) != 0:
        raise ValueError("C++ demo reported an RGB recovery mismatch")

    thread_rows: list[tuple[int, int, str]] = []
    for line in args.thread_verification.read_text(encoding="utf-8").splitlines():
        fields = dict(item.split("=", 1) for item in line.split())
        thread_rows.append((int(fields["requested"]), int(fields["actual"]), fields["status"]))
    if [row[0] for row in thread_rows] != [1, 2, 4, 8, 16]:
        raise ValueError("thread verification does not cover 1, 2, 4, 8, 16")
    if any(status != "PASS" for _, _, status in thread_rows):
        raise ValueError("one or more thread configurations failed")

    make_comparison(
        original_image,
        encrypted_image,
        recovered_image,
        args.demo_dir / "rgb_demo_comparison.png",
    )
    make_histograms(original, encrypted, args.demo_dir / "rgb_histograms.png")

    original_hash = sha256(original_bytes)
    encrypted_hash = sha256(encrypted_bytes)
    recovered_hash = sha256(recovered_bytes)
    thread_table = "\n".join(
        f"| {requested} | {actual} | {status} |"
        for requested, actual, status in thread_rows
    )
    summary = f"""# RGB image demonstration summary

All hashes below are calculated over decoded interleaved RGB bytes, not PNG
container bytes. The ciphertext PNG stores the AES ciphertext bytes directly as
RGB values without normalization, recoloring, or pixel shuffling.

| Property | Result |
|---|---|
| Source image | `{metrics['source_file']}` |
| Source format | {metrics['source_format']} |
| Width | {metrics['width']} pixels |
| Height | {metrics['height']} pixels |
| Channels | 3 (8-bit RGB) |
| RGB data size | {metrics['rgb_bytes']} bytes |
| AES blocks | {metrics['aes_blocks']} |
| Sequential/OpenMP ciphertext | IDENTICAL |
| Threads tested | 1, 2, 4, 8, 16 |
| RGB recovery | PASS |
| Mismatched bytes/channels | {mismatched_channels} |
| Mismatched pixels | {mismatched_pixels} |
| MSE | {mse:.0f} |
| PSNR | infinity |
| Original RGB SHA-256 | `{original_hash}` |
| Ciphertext RGB SHA-256 | `{encrypted_hash}` |
| Recovered RGB SHA-256 | `{recovered_hash}` |
| Original/recovered hashes | MATCH |
| Original/ciphertext hashes | DIFFERENT |

## Sequential/OpenMP verification

| Requested threads | Actual threads | Result |
|---:|---:|---|
{thread_table}

## Demo timing — not formal benchmark results

| Measurement | Value |
|---|---:|
| Sequential AES encryption | {float(metrics['sequential_time_ms']):.6f} ms |
| OpenMP AES encryption ({metrics['requested_threads']} requested, {metrics['actual_encryption_threads']} actual) | {float(metrics['openmp_encryption_time_ms']):.6f} ms |
| OpenMP AES decryption ({metrics['requested_threads']} requested, {metrics['actual_decryption_threads']} actual) | {float(metrics['openmp_decryption_time_ms']):.6f} ms |
| Sequential throughput | {float(metrics['sequential_throughput_mib_s']):.3f} MiB/s |
| OpenMP throughput | {float(metrics['openmp_encryption_throughput_mib_s']):.3f} MiB/s |

These single-image timings are demonstrative only and are not added to the
formal Milestone 4/5 benchmark dataset.

## Interpretation and security note

`encrypted_rgb.png` is a visualization made by interpreting raw AES-CTR
ciphertext bytes as RGB pixels. It is not an encrypted PNG file container.
Its visual appearance does not prove security; correctness is established by
the NIST tests, sequential/OpenMP equality, and exact RGB recovery.

The fixed development key and counter provide deterministic academic results
only. A real system must never reuse the same AES-CTR key and counter/nonce
sequence for independent plaintexts.
"""
    args.table_output.parent.mkdir(parents=True, exist_ok=True)
    args.table_output.write_text(summary, encoding="utf-8")
    (args.demo_dir / "rgb_demo_summary.md").write_text(summary, encoding="utf-8")

    print("RGB artifact validation: PASS")
    print(f"Dimensions: {original_image.width} x {original_image.height} x 3")
    print(f"RGB bytes: {len(original_bytes)}")
    print(f"Mismatched bytes: {mismatched_channels}")
    print(f"Mismatched pixels: {mismatched_pixels}")
    print(f"MSE: {mse:.0f}")
    print(f"Original RGB SHA-256: {original_hash}")
    print(f"Ciphertext RGB SHA-256: {encrypted_hash}")
    print(f"Recovered RGB SHA-256: {recovered_hash}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
