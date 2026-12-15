# Real-World 600 DPI Handwritten Tamil Evaluation Manifest

## 1. Archive & Privacy Boundaries
- **Baseline Archive:** `tests/fixtures/real_world_600dpi/Full_page_sample_test.zip` (`98ad5518c7346febe3f71913c0fcb6479683509832f2424c9ad6ff1c2817f163`)
- **Latest Reference Archive:** `tests/fixtures/real_world_600dpi/Full_page_sample_test_new.zip` (`9b1a55c1c94c8d2ea15ef58577b31e7837a040aae5d695a3cd9bf83774860233`)
- **Ground-Truth Transcriptions:** Local manual transcriptions at `tests/fixtures/real_world_600dpi/ground_truth/gt_sample_1..4.txt` (handwritten wording/spellings preserved as authority).
- **Git Status:** Private archives (`tests/fixtures/real_world_600dpi/*.zip`) and raw handwritten images/transcripts are excluded from Git tracking and never committed to public Git history.
- **Sample Image Specifications:** 4 full-page JPEG scans (`Full_page_sample_1..4`), each `4960 x 7014` pixels, RGB, `600x600` DPI.

## 2. Protected Model & Vocabulary Hashes
- `checkpoints/crnn/best_model_finetuned_inference_only.pt`: `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392`
- `checkpoints/crnn/best_model.pt`: `cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb`
- `reports/tamil_ctc_char_vocab.json`: `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` (`73` classes: `<blank>`, `-`, Tamil characters/numerals; no `.`, `,`, `?`, `!`, `:`, `;`, `"`)
- `checkpoints/crnn/tamil_ctc_char_vocab.json`: `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7`

## 3. Baseline vs. Updated Pipeline Metrics (Android Termux Server `127.0.0.1:8000`)
All four 600 DPI scans were processed end-to-end through `/api/ocr/preflight`, `/api/ocr/document`, `/api/export/txt`, `/api/export/docx`, and `/api/export/pdf` with live `/proc/<PID>/status` memory monitoring (`VmHWM` / `VmRSS` in MiB/MB):

| Sample | JPEG Draft Scale | Preprocessed Size | Preflight (s) | OCR (s) | Detected Lines | Detected Words | Stage-A HW Punct | Stage-B Restored Punct | DOCX Paras | PDF Pages | VmHWM | VmRSS |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Sample 1 | 1/2 | `1556 x 2200` | 2.59 | 9.80 | 15 | 72 | 8 | 4 | 17 | 1 | 382.22 MB | 334.55 MB |
| Sample 2 | 1/2 | `1556 x 2200` | 1.20 | 9.04 | 15 | 74 | 3 | 6 | 17 | 1 | 430.14 MB | 334.62 MB |
| Sample 3 | 1/2 | `1556 x 2200` | 1.24 | 9.19 | 16 (was 12) | 75 (was 45) | 7 | 3 | 18 | 1 | 430.14 MB | 334.63 MB |
| Sample 4 | 1/2 | `1556 x 2200` | 1.27 | 11.25 | 19 | 97 | 10 | 0 | 21 | 1 | 431.86 MB | 335.45 MB |

Key verified improvements:
- **Sample 3 Segmentation Recovery:** Capping `segment_lines()` horizontal projection smoothing (`win = max(3, min(9, int(h * 0.02)))`) prevented the 44 px window from erasing 20–35 px inter-line valleys, recovering `12 -> 16` lines and `45 -> 75` words. Adding adjacent-line stroke overhang filtering and a short-line spacing guard inside `PageSegmenter.process_page()` eliminated 3 phantom overhang slivers (`வ` on line 5, `த` on lines 10 and 13) and merged the split word on line 15 (`75 -> 70` words), improving Sample 3 CER from `8.13%` to `6.71%` and WER from `46.38%` to `39.13%` with zero regression on Samples 1, 2, or 4.
- **Two-Stage Punctuation:** Stage-A (`src/ocr/punctuation.py`) detects visual handwritten punctuation marks (`:`, `...`, `.`, `,`, `"`, `-`) prior to CRNN without altering the 73-class CTC vocabulary; Stage-B restores contextual punctuation into `enhanced_text` while keeping `original_text` preserved internally in API responses.
- **DOCX/PDF Visual Verification:** Upgraded DOCX and PDF export layout to A4 (`210 × 297 mm` / `8.27 × 11.69 in`) with left alignment, heading emphasis, `widow_control` / anti-orphan heading pagination, and Noto Sans Tamil glyph shaping verified visually via `pypdfium2` across all 4 samples.

## 4. Reproducible Ground-Truth CER / WER Evaluation
- **Evaluation Script:** `tests/evaluate_real_world_ocr.py` (`python tests/evaluate_real_world_ocr.py --run-live`)
- **Normalization Methodology:** Canonical Unicode `NFC` + `LF` line endings; `normalized` collapses repeated inline whitespace and blank lines while preserving handwritten spellings and punctuation sensitivity; `punctuation_insensitive` strips `[.,?!:;"'()-\\u201c\\u201d\\u2018\\u2019\\u2026]`.
- **Archive Baseline (`Full_page_sample_test_new.zip` enhanced TXT) vs. Live M1 After Fix:**

| Sample | Archive Norm CER | Live M1 Norm CER | Archive Norm WER | Live M1 Norm WER |
|---|---:|---:|---:|---:|
| Sample 1 | 3.94% (22/559) | 3.94% (22/559) | 34.29% (24/70) | 34.29% (24/70) |
| Sample 2 | 5.01% (28/559) | 5.01% (28/559) | 33.33% (23/69) | 33.33% (23/69) |
| Sample 3 | 8.13% (46/566) | **6.71% (38/566)** | 46.38% (32/69) | **39.13% (27/69)** |
| Sample 4 | 3.78% (27/715) | 3.78% (27/715) | 21.43% (21/98) | 21.43% (21/98) |
| **Overall** | 5.13% (123/2399) | **4.79% (115/2399)** | 32.68% (100/306) | **31.05% (95/306)** |

