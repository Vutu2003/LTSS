# RGB image demonstration design

## 1. Objective

Milestone 6 applies the existing sequential and OpenMP AES-128-CTR transforms
to the decoded pixel bytes of a real RGB image. The demonstration produces a
direct ciphertext visualization, reconstructs the image after CTR decryption,
and validates the result byte by byte and pixel by pixel.

This milestone does not encrypt the compressed PNG container and does not
change the AES or OpenMP algorithms.

## 2. RGB image representation

The image module exposes:

```cpp
struct RGBImage {
    std::size_t width;
    std::size_t height;
    std::vector<std::uint8_t> pixels;
};
```

Every valid object satisfies:

```text
pixels.size() == width × height × 3
```

All channels are unsigned 8-bit values. Width and height must be positive.

## 3. Image decoding

`load_png_rgb()` is a small project-owned, non-interlaced PNG decoder under
`src/image/`. It parses PNG chunks and filters while using the system zlib
runtime only to decompress the PNG data stream. AES remains independent of
image parsing.

Supported input layouts are:

- 8-bit RGB;
- 8-bit RGBA, converted by discarding alpha;
- 8-bit grayscale, converted by replicating gray to R, G, and B;
- 8-bit grayscale with alpha, converted to RGB and alpha discarded; and
- 1-, 2-, 4-, or 8-bit indexed color, converted through the PNG palette.

Interlaced and unsupported high-bit-depth PNGs fail explicitly rather than
being processed with an ambiguous layout. PNG chunk CRCs are checked.

The selected source, `data/input/test.png`, is already a non-interlaced,
8-bit/color RGB PNG, so no alpha, grayscale, or palette conversion was needed.
It decoded to 1086 × 1448 × 3 and 4,717,584 RGB bytes.

## 4. RGB memory layout

Pixels are row-major and interleaved:

```text
R0 G0 B0 R1 G1 B1 R2 G2 B2 ...
```

The image module owns this interpretation. The crypto module receives only a
flat `std::vector<uint8_t>` and has no dependency on PNG, dimensions, rows,
pixels, or color channels.

## 5. AES-CTR encryption

The complete pipeline is:

```text
Source PNG
    ↓ PNG decode to RGB8
W × H × 3 interleaved bytes
    ↓ existing AES-CTR transform
Ciphertext bytes of identical length
    ↓ direct RGB interpretation
Ciphertext visualization PNG
```

CTR does not add padding. For `N` RGB bytes, the number of counter blocks is:

```text
ceil(N / 16)
```

The real image contains 4,717,584 bytes and therefore 294,849 AES blocks.

## 6. OpenMP block-level processing

Parallel decomposition remains identical to Milestones 2–5:

```text
RGB byte stream
    ↓
AES block 0  AES block 1  AES block 2  ...
    ↓ schedule(static)
OpenMP worker threads
```

Threads process AES-CTR blocks, not image rows, individual pixels, or separate
R/G/B channels. Each iteration computes `Counter_0 + block_index`, encrypts the
counter, and XORs the corresponding byte range. This preserves the validated
block independence and produces the same bytes for every thread count.

## 7. Ciphertext RGB visualization

CTR ciphertext has the same length as plaintext. `encrypted_rgb.png` is made
by mapping bytes directly:

```text
C0 C1 C2 → encrypted pixel 0 (R, G, B)
C3 C4 C5 → encrypted pixel 1 (R, G, B)
...
```

No normalization, histogram equalization, rescaling, recoloring, random noise,
or pixel shuffling is applied. The PNG is a presentation container for the raw
ciphertext RGB values; it is not an encrypted version of the source PNG file
structure.

The visualization no longer preserves visible spatial structure from the
source. This appearance is not a proof of cryptographic security. Security and
correctness rely on the cipher design, NIST known-answer tests, implementation
validation, and exact recovery.

## 8. AES-CTR decryption

CTR encryption and decryption use the same XOR transform:

```text
plaintext  XOR AES(counter) = ciphertext
ciphertext XOR AES(counter) = plaintext
```

The demo passes the ciphertext through the existing OpenMP CTR function with
the identical AES key and initial counter. It does not implement AES inverse
rounds.

## 9. Pixel-level validation

The C++ executable directly compares the original and recovered vectors and
calculates:

- mismatched RGB bytes/channel values;
- pixels with at least one mismatched channel;
- mean squared error; and
- PSNR, reported as infinity when MSE is zero.

A separate Python artifact step reopens all three generated PNGs, checks their
RGB mode and dimensions, repeats the byte/pixel/MSE validation, and computes
SHA-256 over decoded RGB bytes rather than encoded PNG containers.

The measured result is zero mismatched bytes, zero mismatched pixels, MSE 0,
and infinite PSNR.

## 10. Sequential versus OpenMP validation

`scripts/demo/run_rgb_demo.sh` executes the actual image with requested team
sizes 1, 2, 4, 8, and 16. Each run computes an independent V0 ciphertext and a
V1 ciphertext, compares them directly, then performs a round trip. Temporary
per-thread images are removed; only one final visualization set is retained.

| Requested threads | Actual threads | Ciphertext result |
|---:|---:|---|
| 1 | 1 | PASS |
| 2 | 2 | PASS |
| 4 | 4 | PASS |
| 8 | 8 | PASS |
| 16 | 16 | PASS |

The self-contained CTest uses a deterministic 64 × 64 RGB buffer, verifies the
same thread matrix, performs recovery, and tests a byte-exact PNG write/read
round trip without depending on the user's image.

## 11. Demo results

| Property | Result |
|---|---|
| Source | `data/input/test.png` |
| Source layout | PNG, RGB, 8-bit/channel, non-interlaced |
| Dimensions | 1086 × 1448 × 3 |
| Pixels | 1,572,528 |
| RGB bytes | 4,717,584 |
| AES blocks | 294,849 |
| Sequential/OpenMP ciphertext | IDENTICAL for 1/2/4/8/16 threads |
| RGB recovery | PASS |
| Mismatched bytes | 0 |
| Mismatched pixels | 0 |
| MSE | 0 |
| PSNR | infinity |

RGB buffer hashes:

```text
Original:   61ec18501b6e71360705ea01db22928d1ae696466dd961bdad801b15d909bcee
Ciphertext: 3fd016dd276aa23b58d5ca7142a0c2f2da0fd21bad5259139e2714be90577694
Recovered:  61ec18501b6e71360705ea01db22928d1ae696466dd961bdad801b15d909bcee
```

The final eight-thread run also reports single-image timing, explicitly labeled
`DEMO TIMING — NOT FORMAL BENCHMARK RESULTS`. These values are not written to
the Milestone 4/5 performance dataset and support no new scaling claim.

## 12. AES block mapping

AES block boundaries occur every 16 bytes, while one RGB pixel occupies three
bytes. Since 16 is not divisible by 3, a block boundary can occur inside a
pixel: one block may end after an R or G channel and the next block continues
with the remaining channel. This is valid because AES-CTR treats the input as a
byte stream and requires no semantic alignment with pixels.

## 13. Security notes

The fixed development key and initial counter are reused only to make academic
tests deterministic and comparable with previous milestones. This is not
production key management. Reusing the same AES-CTR key and counter/nonce
sequence for independent plaintexts reveals relationships between plaintexts
and is unsafe.

## 14. Limitations

- The project-owned loader supports the PNG layouts listed above, not every
  image format or every PNG bit-depth/interlace combination.
- Alpha is intentionally discarded because the demonstration requires exactly
  three RGB channels.
- The recovered PNG container need not match the source file bytes; validation
  compares decoded RGB pixels.
- Histogram and noise-like appearance are explanatory visualizations, not
  security tests.
- Demo timing is a single-image observation, not a formal benchmark.

## 15. Conclusion

The existing AES-CTR and OpenMP implementations operate correctly on a real
decoded RGB image without image-specific cryptographic changes. Sequential and
OpenMP ciphertexts match for all required team sizes, and decrypting the
ciphertext recovers every RGB channel exactly. The generated images and hashes
provide presentation-ready evidence while keeping formal benchmark artifacts
unchanged.
