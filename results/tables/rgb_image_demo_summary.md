# RGB image demonstration summary

All hashes below are calculated over decoded interleaved RGB bytes, not PNG
container bytes. The ciphertext PNG stores the AES ciphertext bytes directly as
RGB values without normalization, recoloring, or pixel shuffling.

| Property | Result |
|---|---|
| Source image | `data/input/waterfall_rgb.png` |
| Source format | PNG |
| Width | 1600 pixels |
| Height | 900 pixels |
| Channels | 3 (8-bit RGB) |
| RGB data size | 4320000 bytes |
| AES blocks | 270000 |
| Sequential/OpenMP ciphertext | IDENTICAL |
| Threads tested | 1, 2, 4, 8, 16 |
| RGB recovery | PASS |
| Mismatched bytes/channels | 0 |
| Mismatched pixels | 0 |
| MSE | 0 |
| PSNR | infinity |
| Original RGB SHA-256 | `db5b9bec605ebdcd0c5eeb6926885652c9f07beb9ad7ae0804e2c1cd31b196d0` |
| Ciphertext RGB SHA-256 | `a0ab161bf88b8ff2f170945c87991e5ce36d83141e7c572176824aeb2ae3a95f` |
| Recovered RGB SHA-256 | `db5b9bec605ebdcd0c5eeb6926885652c9f07beb9ad7ae0804e2c1cd31b196d0` |
| Original/recovered hashes | MATCH |
| Original/ciphertext hashes | DIFFERENT |

## Sequential/OpenMP verification

| Requested threads | Actual threads | Result |
|---:|---:|---|
| 1 | 1 | PASS |
| 2 | 2 | PASS |
| 4 | 4 | PASS |
| 8 | 8 | PASS |
| 16 | 16 | PASS |

## Demo timing — not formal benchmark results

| Measurement | Value |
|---|---:|
| Sequential AES encryption | 36.467679 ms |
| OpenMP AES encryption (8 requested, 8 actual) | 10.156049 ms |
| OpenMP AES decryption (8 requested, 8 actual) | 9.460101 ms |
| Sequential throughput | 112.973 MiB/s |
| OpenMP throughput | 405.657 MiB/s |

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

Ảnh đầu vào gốc của lần chạy này là `data/input/waterfall.jpg` (JPEG, 1600 × 900). Ảnh được giải mã sang `data/input/waterfall_rgb.png` trước khi đưa vào module PNG của C++; mọi byte RGB sau giải mã được giữ nguyên. Xem `results/demo/input_provenance.json` để đối chiếu SHA-256.
