# Real-World 600 DPI Handwritten Tamil OCR Evaluation

- **Source Mode:** `live_m1`
- **Ground Truth Directory:** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR/tests/fixtures/real_world_600dpi/ground_truth`
- **Normalization:** Unicode NFC + LF line-endings; raw_nfc compares exact lines, normalized collapses repeated inline whitespace and blank lines while keeping punctuation sensitive; punctuation_insensitive strips [.,?!:;"'()-\u201c\u201d\u2018\u2019\u2026]. Handwritten spellings in ground truth are preserved untouched.
- **Formulas:** `CER = (S + D + I) / N`, `WER = (wS + wD + wI) / M` (micro-averaged across reference totals).

## Per-Sample & Overall Results

| Sample | Status | Raw NFC CER | Norm CER | Norm WER | No-Punct CER | No-Punct WER | Ref Chars / Words |
|---|---|---:|---:|---:|---:|---:|---|
| Sample 1 | `evaluated` | 3.73% | 3.76% (21/559) | 31.43% (22/70) | 3.30% | 27.14% | 559 / 70 |
| Sample 2 | `evaluated` | 4.09% | 3.76% (21/559) | 21.74% (15/69) | 3.12% | 18.84% | 559 / 69 |
| Sample 3 | `evaluated` | 6.47% | 6.36% (36/566) | 31.88% (22/69) | 5.44% | 28.99% | 566 / 69 |
| Sample 4 | `evaluated` | 3.32% | 2.52% (18/715) | 17.35% (17/98) | 1.88% | 14.29% | 715 / 98 |
| **Overall** | `4/4` | 4.34% | **4.00%** (96/2399) | **24.84%** (76/306) | 3.34% | 21.57% | 2399 / 306 |
