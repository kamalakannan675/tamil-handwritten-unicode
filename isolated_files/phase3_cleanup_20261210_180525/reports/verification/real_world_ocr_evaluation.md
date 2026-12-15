# Real-World 600 DPI Handwritten Tamil OCR Evaluation

- **Source Mode:** `live_m1`
- **Ground Truth Directory:** `/storage/emulated/0/Tamil-Handwritten-OCR/tests/fixtures/real_world_600dpi/ground_truth`
- **Normalization:** Unicode NFC + LF line-endings; raw_nfc compares exact lines, normalized collapses repeated inline whitespace and blank lines while keeping punctuation sensitive; punctuation_insensitive strips [.,?!:;"'()-\u201c\u201d\u2018\u2019\u2026]. Handwritten spellings in ground truth are preserved untouched.
- **Formulas:** `CER = (S + D + I) / N`, `WER = (wS + wD + wI) / M` (micro-averaged across reference totals).

## Per-Sample & Overall Results

| Sample | Status | Raw NFC CER | Norm CER | Norm WER | No-Punct CER | No-Punct WER | Ref Chars / Words |
|---|---|---:|---:|---:|---:|---:|---|
| Sample 1 | `evaluated` | 3.91% | 3.94% (22/559) | 34.29% (24/70) | 3.49% | 30.00% | 559 / 70 |
| Sample 2 | `evaluated` | 5.33% | 5.01% (28/559) | 33.33% (23/69) | 4.40% | 31.88% | 559 / 69 |
| Sample 3 | `evaluated` | 6.82% | 6.71% (38/566) | 39.13% (27/69) | 5.44% | 31.88% | 566 / 69 |
| Sample 4 | `evaluated` | 4.57% | 3.78% (27/715) | 21.43% (21/98) | 2.32% | 16.33% | 715 / 98 |
| **Overall** | `4/4` | 5.12% | **4.79%** (115/2399) | **31.05%** (95/306) | 3.82% | 26.47% | 2399 / 306 |
