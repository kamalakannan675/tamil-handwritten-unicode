# Phase 4 — Real-World Tamil Handwritten OCR Accuracy Benchmark

- **Release Baseline Commit:** `c7e8b139294cb34c8208c106e1cba188d8c33b40`
- **Environment:** Python `3.14.10` (`android`/`aarch64`), PyTorch `2.15.0` (CPU inference)
- **Production Checkpoint:** `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392`)
- **Production Vocabulary:** `reports/tamil_ctc_char_vocab.json` (`421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7`)
- **Dataset Source Archive:** `tests/fixtures/real_world_600dpi/Full_page_sample_test_newest.zip` (`812fd97cb5e6d77f840bfc106bb60b396cc16565b16080da1b4a082ef34cb2c9`)
- **JSON Report:** `phase4_benchmark_report.json`

---

## 1. Dataset Inventory & Ground-Truth Pairing Verification

All 4 archives under `tests/fixtures/real_world_600dpi/` contain the same 4 underlying 600 DPI JPEG scans (`4960 x 7014`, RGB, `34,789,440` pixels):

| Sample | Image Archive Member | Image SHA-256 (Prefix) | Ground Truth | GT SHA-256 (Prefix) | Pairing Matrix Min-CER Match |
|---|---|---|---|---|---|
| Sample 1 | `Full_page_sample_1/Full_page_sample_1.jpg` (`3,042,807` B) | `b6dc4c761c79cb4d...` | `gt_sample_1.txt` (`15` lines, `70` words, `563` chars) | `34305a4ffb5ef234...` | `gt_1` (`3.94%` vs `5.55%`–`75.38%` others) |
| Sample 2 | `Full_page_sample_2/Full_page_sample_2.jpg` (`2,988,317` B) | `49f34d221e832812...` | `gt_sample_2.txt` (`15` lines, `69` words, `563` chars) | `43023ce54ed510c4...` | `gt_2` (`5.01%` vs `6.80%`–`75.38%` others) |
| Sample 3 | `Full_page_sample_3/Full_page_sample_3.jpg` (`2,876,510` B) | `1651895891acdf2e...` | `gt_sample_3.txt` (`16` lines, `69` words, `572` chars) | `11428936615d517b...` | `gt_3` (`6.71%` vs `9.48%`–`75.24%` others) |
| Sample 4 | `Full_page_sample_4/Full_page_sample_4.jpg` (`3,496,437` B) | `e862b994f22af6e5...` | `gt_sample_4.txt` (`19` lines, `98` words, `723` chars) | `6ccaf210ace9c1c3...` | `gt_4` (`3.78%` vs `93.11%`–`94.81%` others) |

---

## 2. Per-Sample & Aggregate Metrics (Live Production Pipeline `enhanced_text`)

> **Normalization Methodology (Non-Concealing):**
> - `raw_nfc`: Exact NFC + LF strings (preserving all newlines and whitespace).
> - `normalized`: Collapses repeated inline whitespace/blank lines, **punctuation-sensitive**.
> - `punctuation_insensitive`: Same as `normalized`, stripping `[.,?!:;"'()-\u201c\u201d\u2018\u2019\u2026]` to isolate core Tamil character recognition from punctuation differences.

| Sample | Raw NFC CER | Norm CER | Norm WER | No-Punct CER | No-Punct WER | Word Exact Match | Line Exact | Page Exact | Lines (Hyp/Ref) | Time |
|---|---:|---:|---:|---:|---:|---:|---|---|---|---:|
| Sample 1 | 3.91% | **3.94%** (22/559) | **34.29%** (24/70) | 3.49% | 30.00% | 70.00% (49/70) | 2/15 | No | 15 / 15 | 11.83s |
| Sample 2 | 5.33% | **5.01%** (28/559) | **33.33%** (23/69) | 4.40% | 31.88% | 73.91% (51/69) | 3/15 | No | 15 / 15 | 8.90s |
| Sample 3 | 6.82% | **6.71%** (38/566) | **39.13%** (27/69) | 5.44% | 31.88% | 65.22% (45/69) | 5/16 | No | 16 / 16 | 8.53s |
| Sample 4 | 4.57% | **3.78%** (27/715) | **21.43%** (21/98) | 2.32% | 16.33% | 78.57% (77/98) | 4/19 | No | 19 / 19 | 10.58s |
| **Aggregate (`4/4`)** | **5.12%** (124/2420) | **4.79%** (115/2399) | **31.05%** (95/306) | **3.82%** (89/2332) | **26.47%** (81/306) | **72.55%** (222/306) | **14/65** | **0/4** | **65 / 65** | 39.83s |

*(Pre-punctuation raw `full_text` aggregate: `raw_nfc` CER `5.66%`, `normalized` CER `5.34%`, `normalized` WER `33.99%`.)*

---

## 3. Unicode Validation & Export Fidelity

| Sample | NFC Valid | Anomalies (`validate_tamil_unicode`) | TXT Exact NFC Match | DOCX Lines Match | PDF Valid + Embedded (`/FontFile2`, `/ToUnicode`, Non-Blank) | PDF Word Match (Best Order) |
|---|---|---|---|---|---|---|
| Sample 1 | True | 0 anomalies (`0`) | True (`1,509` B) | True (`37,459` B) | True (`68,583` B, 1 pg) | `72/72` |
| Sample 2 | True | 0 anomalies (`0`) | True (`1,506` B) | True (`37,459` B) | True (`67,892` B, 1 pg) | `74/74` |
| Sample 3 | True | 1 (`line 5`: `MULTIPLE_VOWEL_SIGNS` `ைெ`) | True (`1,512` B) | True (`37,466` B) | True (`69,471` B, 1 pg) | `69/70` |
| Sample 4 | True | 2 (`line 5`: `CONSECUTIVE_VIRAMA` `ன்்`; `line 15`: `INVALID_VOWEL_COMBINATION` `ஒு`) | True (`1,886` B) | True (`37,505` B) | True (`80,579` B, 1 pg) | `95/96` |
