# Real-World 600 DPI Handwritten Tamil Evaluation Manifest

## 1. Archive & Privacy Boundaries
- **Test Archive:** `tests/fixtures/real_world_600dpi/Full_page_sample_test.zip`
- **Git Status:** Excluded from Git tracking (`*.zip` in `.gitignore`). Neither the raw scanned images nor any personal handwritten transcripts are stored in tracked repository files or committed to Git history.
- **Archive SHA-256:** `98ad5518c7346febe3f71913c0fcb6479683509832f2424c9ad6ff1c2817f163` (`12,843,912` bytes uncompressed)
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
- **Sample 3 Segmentation Recovery:** Capping `segment_lines()` horizontal projection smoothing (`win = max(3, min(9, int(h * 0.02)))`) prevented the 44 px window from erasing 20–35 px inter-line valleys, recovering `12 -> 16` lines and `45 -> 75` words. Bounded horizontal fragment merging in `segment_words_in_line()` prevented isolated right-edge smudges from stretching a word box across the page.
- **Two-Stage Punctuation:** Stage-A (`src/ocr/punctuation.py`) detects visual handwritten punctuation marks (`:`, `...`, `.`, `,`, `"`, `-`) prior to CRNN without altering the 73-class CTC vocabulary; Stage-B optionally produces contextual `enhanced_text` while keeping `original_text` cleanly separated.
- **DOCX/PDF Visual Verification:** Rendered PDF pages (`exported_sample_1`, `exported_sample_3`, `exported_sample_4`) visually inspected with Noto Sans Tamil glyph shaping, paragraph spacing, and clean margins.

## 4. CER / WER & Ground-Truth Verification Policy
- **CER / WER Status:** `NOT TESTED (no verified ground truth available)`
- The `.txt`, `.docx`, and `.pdf` files bundled inside `Full_page_sample_test.zip` are prior baseline OCR predictions, **not** human-verified transcriptions, and therefore cannot be used to compute CER or WER.
- **Manual Ground-Truth Verification Workflow:**
  1. Have a human reviewer transcribe each page image (`Full_page_sample_1..4`) into UTF-8 NFC Tamil text (`gt_sample_<N>.txt`), kept locally outside Git.
  2. Compare both `original_text` and `enhanced_text` returned by `/api/ocr/document` against `gt_sample_<N>.txt` using standard Levenshtein edit distance at Unicode grapheme/character level (CER) and whitespace/punctuation-delimited token level (WER).
  3. Record separate CER/WER tables for raw M1+Stage-A (`original_text`) vs. Stage-B (`enhanced_text`) to ensure contextual punctuation restoration never degrades character fidelity.
