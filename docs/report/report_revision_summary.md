# Final report revision summary

## Previous structure

8 main chapters; 44 PDF pages; 17 figures; 17 tables (15 numbered plus 2 front-matter tables).

1. Giới thiệu
2. Cơ sở lý thuyết
3. Thiết kế hệ thống và thuật toán
4. Song song hóa AES-CTR bằng OpenMP
5. Hiện thực và phương pháp thực nghiệm
6. Kết quả thực nghiệm và phân tích hiệu năng
7. Trình diễn mã hóa ảnh RGB
8. Kết luận và hướng phát triển

## New structure

5 main chapters; 39 PDF pages; 17 figures; 16 tables (14 numbered plus 2 front-matter tables).
Each chapter has four major sections. References remain outside the numbered chapters.

1. GIỚI THIỆU VÀ TỔNG QUAN ĐỀ TÀI
2. CƠ SỞ LÝ THUYẾT AES-CTR VÀ THIẾT KẾ THUẬT TOÁN
3. SONG SONG HÓA BẰNG OPENMP VÀ HIỆN THỰC
4. PHƯƠNG PHÁP THỰC NGHIỆM VÀ PHÂN TÍCH HIỆU NĂNG
5. TRÌNH DIỄN ẢNH RGB, KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## Major merges

- Previous Chapter 1 and the overall architecture from Chapter 3 form new Chapter 1.
- AES/CTR theory from Chapter 2 and the sequential CTR/RGB mapping from Chapter 3 form new Chapter 2.
- Previous Chapter 4 and implementation/correctness material from Chapter 5 form new Chapter 3.
- Previous Chapter 5 methodology and the complete Chapter 6 performance evaluation form new Chapter 4.
- Previous Chapters 7 and 8 form new Chapter 5; the image verification remains detailed, while conclusions and future work are condensed.
- OpenMP concepts now appear where used in Chapter 3. Metric definitions and Amdahl/strong-scaling interpretation are placed in Chapter 4.

## Content reductions

Removed the second detailed AES-round explanation and pseudocode from the former
algorithm chapter. CTR counter construction is explained fully once in Chapter 2;
Chapter 3 uses it to analyze independence. Shared/private classification appears
once. Correctness tests and implementation architecture are consolidated. The
repetitive module inventory table was removed; the architecture figure remains.
Repeated image-block explanation and security notes were merged into the theory
and final limitations. Chapter conclusions now focus on the research question.

Markdown source word count: 8,913 before, 8,369 after.
Page count fell from 44 to 39 without padding. The performance chapter
retains all previous result paragraphs, all six numerical evaluation tables and
all nine performance plots, with brief added lead-ins and interpretations.

## Preserved content

- Benchmark results preserved: YES. Runtime, speedup, efficiency, throughput,
  standard deviation, CV and one-thread overhead values are unchanged.
- Performance figures preserved: YES. All 9 PNGs are byte-for-byte unchanged.
- Performance analysis preserved: YES. The 1 MiB four-thread minimum, positive
  OMP1 overhead, sub-linear scaling, falling efficiency and high CV remain visible.
- Best observations remain 6.849x speedup and 675.723 MiB/s mean throughput at
  256 MiB/16 threads; two threads remain near 95% efficiency.
- RGB results preserved: YES. 1086 × 1448, 3 channels, 1,572,528 pixels,
  4,717,584 bytes and 294,849 blocks; exact recovery, zero mismatches, MSE 0,
  PSNR infinity and the original buffer hashes remain unchanged.
- All 17 useful figures remain. The image comparison now embeds the existing
  `results/demo/rgb_demo_comparison.png` directly; the previous report derivative
  remains on disk unchanged.
- No raw 300-row table was added. No benchmark, image encryption or CTest rerun
  was needed for this editorial task. Historical correctness evidence is retained;
  decoded PNG equality was independently rechecked.

## CPU correction

Old incorrect CPU reference: Intel Core i7-1360P.
Correct CPU: Intel Core i5-13400F.

Locally verified with lscpu and /proc/cpuinfo: matching CPU model, one socket,
10 physical cores, 16 online logical CPUs. The detailed topology shows six
cores with two logical CPUs each and four with one. This agrees with Intel's
6 P-core / 4 E-core specification. Local cache totals: L1d 416 KiB,
L1i 448 KiB, L2 9.5 MiB, L3 20 MiB. Local advertised frequency limits:
800–4600 MHz; four single-thread cores expose 3300 MHz maxima. These limits
are not recorded per-run operating frequencies. Only model/topology are included
in the formal report; speculative benchmark frequency claims are not introduced.

Evidence: `docs/report/hardware_verification.txt` and Intel's official reference
[Core i5-13400F specifications](https://www.intel.com/content/www/us/en/products/sku/230501/intel-core-i513400f-processor-20m-cache-up-to-4-60-ghz/specifications.html).

The original raw benchmark metadata retains its previous CPU label intentionally;
this correction is documented in report_sources.md. Raw experimental metadata is
not silently rewritten. The incorrect 12-core and 4P/8E descriptions were removed
from current report sources, design/methodology/performance documents and affected
milestone reports. README identifies the corrected CPU. The auxiliary visual
explainer was regenerated with its corrected CPU caption and unchanged results.

Compiler/CMake versions and flags were verified from the saved experimental
metadata and build records. The present inspection environment has no g++/cmake;
its Ubuntu release is not substituted for the historical experiment's OS version.
The formal report retains Ubuntu Linux, GNU/G++ 13.3.0, CMake 3.28.3,
C++17, OpenMP 4.5 and the original Release flags.

## Validation

| Check | Result |
|---|---|
| Incorrect i7 references remaining in final source / DOCX / PDF | 0 / 0 / 0 |
| Benchmark numeric changes | NONE |
| Benchmark raw CSV and metadata changes | NONE |
| Summary CSV changes | NONE |
| Protected artifact hash differences | 0 of 46 |
| Unchanged retained content tables | 13 |
| Benchmark cells verified against summary CSV | 143 |
| Raw samples / configurations / samples each | 300 / 30 / 10 |
| Maximum recomputed summary absolute error | 4.999947123e-10 (rounding tolerance) |
| Broken figure refs | 0 |
| Broken table refs | 0 |
| TOC updated | PASS — all 26 entries verified against actual pages |
| Figure/table lists | PASS — all 31 caption page numbers verified |
| DOCX table export equals source | PASS |
| DOCX ZIP integrity | PASS |
| RGB recovery independently verified | PASS |
| PDF visual inspection | PASS — all 39 pages rendered and reviewed |

`docs/report/report_validation.json` records the reproducible automated checks.
The formal DOCX and PDF were built together from the same revised Markdown;
final publication occurs after the two-pass caption-page checks succeed.

## Formatting and layout

A4, established margins, Times New Roman declarations (body 13 pt, Heading 1
16 pt bold, Heading 2 14 pt bold, Heading 3 13 pt bold), justified body and
1.3 spacing are retained. The existing font substitution remains: this rendering
environment lacks Times New Roman, so the PDF uses Liberation Serif. This is the
same limitation as the original report. No font installation was performed.

The TOC uses compact 11 pt entries to avoid an overflow blank page. Short tables
are kept intact to avoid split rows. The OpenMP snippet now preserves all code
lines. Captions and in-text references were renumbered by chapter; figure lead-ins
and interpretation accompany the result plots. Cover identity placeholders are
preserved because the project does not supply verified personal details.

## Output and backup

- Revised DOCX: `Final_Report_AES_OpenMP.docx`
- Revised PDF: `Final_Report_AES_OpenMP.pdf`
- Editorial source: `docs/report/final_report_content.md`
- Source traceability: `docs/report/report_sources.md`
- Original outputs/sources/supporting documents:
  `docs/report/backups/2026-10-05_before_revision/`

Build: `/usr/bin/python3 scripts/report/generate_final_report.py`.
Read-only numerical/artifact validation:
`python3 scripts/report/validate_final_report.py`.

Final visual review covered every page in order, with a larger preview of the
OpenMP implementation page. No blank pages, orphan headings, detached figure
captions, clipped tables or horizontal margin violations remain. All captions
and tables are readable at the preserved report scale. Rendered review files
are in `/tmp/ltss-report-final/` (temporary previews, not report dependencies).

After the final pragma continuation fix, all 39 pages were rendered again. Pixel comparisons showed only page 18 changed; that page was reviewed again. Final output hashes are recorded in report_validation.json.
